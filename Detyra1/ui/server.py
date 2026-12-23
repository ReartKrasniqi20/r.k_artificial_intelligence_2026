"""
Web UI for Detyra 1 - Uninformed Search Techniques
===================================================

Starts a small local web server (standard library only) that serves one page
for all four tasks: Social Golfers (DFS backtracking), Sudoku (BFS), Latin
Square (IDDFS) and the search trees of Task 4. The page calls the real solvers
from the task folders, so the numbers shown are exactly what the CLI prints.

Usage:
    python3 ui/server.py            # opens http://localhost:8000
    python3 ui/server.py --port 8080 --no-browser
"""

import argparse
import json
import math
import multiprocessing as mp
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "02_sudoku"))
sys.path.insert(0, str(ROOT / "03_latin_square"))
sys.path.insert(0, str(ROOT / "01_social_golfers"))
sys.path.insert(0, str(ROOT / "04_search_trees"))

import sudoku  # noqa: E402
import latin_square as ls  # noqa: E402
import social_golfers as sg  # noqa: E402
import search_tree  # noqa: E402
import eight_puzzle  # noqa: E402
import missionaries_cannibals as mc  # noqa: E402
import rotating_workforce as rws  # noqa: E402

INDEX = Path(__file__).resolve().parent / "index.html"
TIME_LIMIT = 30  # seconds per solver run; a run that takes longer is stopped


# --- Sudoku ------------------------------------------------------------------
def sudoku_landscape(grid):
    empty = grid.count(0)
    product = 1
    for i in range(81):
        if grid[i] == 0:
            product *= len(sudoku.candidates(grid, i))
    return {
        "givens": 81 - empty,
        "empty": empty,
        "naive_log10": empty * math.log10(9),
        "pruned_log10": math.log10(product) if product else 0,
    }


def sudoku_job(grid, algo):
    stats = {"expanded": 0, "generated": 0}
    t = time.perf_counter()
    if algo == "bfs":
        solved = sudoku.solve_bfs(grid, stats)
    else:
        solved = sudoku.solve_backtracking(grid, stats)
    stats["time"] = time.perf_counter() - t
    stats["solution"] = list(solved) if solved else None
    stats["objective"] = sudoku.objective(solved) if solved else None
    return stats


# --- Latin square --------------------------------------------------------------
def latin_landscape(n):
    known = ls.KNOWN_LATIN_SQUARES.get(n)
    return {
        "naive_log10": n * n * math.log10(n) if n > 1 else 0,
        "perms_log10": n * math.log10(math.factorial(n)),
        "known_log10": math.log10(known) if known else None,
    }


def latin_job(n, algo):
    s = ls.LatinSquare(n)
    iterations = []
    t = time.perf_counter()
    if algo == "iddfs":
        ok = False
        for limit in range(len(s.cells) + 1):
            before = s.nodes
            result = s.depth_limited(0, limit)
            iterations.append({"limit": limit, "nodes": s.nodes - before, "result": result})
            if result == ls.FOUND:
                ok = True
                break
            if result == ls.FAILURE:
                break
    else:
        ok = s.solve_backtracking()
    return {
        "time": time.perf_counter() - t,
        "nodes": s.nodes,
        "solution": s.grid if ok else None,
        "objective": ls.objective(s.grid) if ok else None,
        "iterations": iterations,
    }


# --- Social golfers ------------------------------------------------------------
def golfers_landscape(g, s, w):
    per_week = sg.partitions_per_week(g, s)
    ub = sg.upper_bound_weeks(g, s)
    return {
        "n": g * s,
        "per_week": per_week,
        "all_log10": w * math.log10(per_week) if per_week > 1 else 0,
        "fixed_log10": (w - 1) * math.log10(per_week) if per_week > 1 else 0,
        "upper_bound": ub if ub != float("inf") else None,
    }


def golfers_job(g, s, w):
    solver = sg.SocialGolfers(g, s, w)
    t = time.perf_counter()
    ok = solver.solve()
    return {
        "time": time.perf_counter() - t,
        "nodes": solver.nodes,
        "backtracks": solver.backtracks,
        "schedule": solver.schedule if ok else None,
        "objective": sg.objective(solver.schedule, solver.n) if ok else None,
    }


def golfers_max_job(g, s):
    best, schedule, tries = sg.max_weeks(g, s, time_per_week=20)
    return {"best": best, "schedule": schedule, "tries": tries,
            "objective": sg.objective(schedule, g * s) if schedule else None,
            "time": sum(t["time"] for t in tries), "nodes": sum(t["nodes"] for t in tries),
            "backtracks": sum(t["backtracks"] for t in tries)}


# --- Search trees (task 4) --------------------------------------------------------
PATH_CAP = 400  # DFS can return paths with 100 000+ steps; send only the start


def make_problem(kind, params):
    if kind == "puzzle":
        start = eight_puzzle.parse(str(params.get("start", "")))
        return eight_puzzle.EightPuzzle(start)
    if kind == "mc":
        return mc.MissionariesCannibals(int(params.get("n", 3)), int(params.get("boat", 2)))
    if kind == "rws":
        inst = rws.INSTANCES[params.get("instance", "four")]
        return rws.RotatingWorkforce(inst["employees"], inst["demand"], inst["work"], inst["off"])
    raise ValueError("unknown problem")


def tree_landscape(kind, problem):
    if kind == "puzzle":
        L = eight_puzzle.landscape()
        return {"rows": [["Board arrangements, 9!", math.log10(L["arrangements"])],
                         ["Reachable from this start, 9!/2", math.log10(L["reachable"])]],
                "text": "Branching factor 2 to 4 (about 2.67). Every solvable board needs at most 31 moves.",
                "solvable": eight_puzzle.solvable(problem.start)}
    if kind == "mc":
        L = mc.landscape(problem.n)
        return {"rows": [[f"All states ({problem.n}+1)² × 2", math.log10(L["total"])],
                         ["Safe states", math.log10(L["valid"])]],
                "text": "Tiny space, but every crossing can be undone, so the tree is full of repeated states.",
                "solvable": True}
    L = rws.landscape(problem)
    return {"rows": [[f"Any shift on any day, 4^{problem.length}", math.log10(L["naive"])],
                     ["Respecting the daily demand", math.log10(L["with_demand"])]],
            "text": f"Every solution lies at depth {problem.length} (one level per day).",
            "solvable": True}


def tree_job(kind, params, algo, depth_limit):
    problem = make_problem(kind, params)
    res = search_tree.solve(problem, algo, time_limit=TIME_LIMIT - 2,
                            max_nodes=2_000_000 if kind == "rws" else 3_000_000, depth_limit=depth_limit)
    if res["solved"]:
        res["objective"] = goal_objective(kind, problem, res["path"][-1]["state"])
    res["path_length"] = len(res["path"])
    res["path"] = res["path"][:PATH_CAP]
    return res


def goal_objective(kind, problem, shown):
    """Objective f of the state the search stopped at (0 = goal)."""
    if kind == "puzzle":
        return eight_puzzle.objective(eight_puzzle.parse(shown))
    if kind == "mc":
        m, c = int(shown[0]), int(shown[2])  # "3M3C B| 0M0C"
        return mc.objective((m, c), problem.n)
    return rws.objective(shown, problem)


# --- run a job in a child process so a slow search can be stopped -------------
def _worker(q, fn, args):
    try:
        q.put(("ok", fn(*args)))
    except Exception as e:  # pragma: no cover - reported to the page
        q.put(("error", str(e)))


def run_limited(fn, *args, limit=TIME_LIMIT):
    q = mp.Queue()
    p = mp.Process(target=_worker, args=(q, fn, args), daemon=True)
    p.start()
    try:
        status, value = q.get(timeout=limit)
    except Exception:
        p.kill()
        return {"timeout": True, "limit": limit}
    p.join()
    if status == "error":
        return {"error": value}
    return value


# --- HTTP ------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet

    def send_json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = INDEX.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/puzzles":
            self.send_json({k: list(sudoku.parse(v)) for k, v in sudoku.PUZZLES.items()})
        elif self.path == "/api/presets":
            self.send_json({
                "eight_puzzle": eight_puzzle.LEVELS,
                "rws": {k: {"employees": v["employees"], "demand": v["demand"], "work": v["work"], "off": v["off"]}
                        for k, v in rws.INSTANCES.items()},
            })
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "bad request"}, 400)

        if self.path == "/api/sudoku":
            cells = req.get("grid", [])
            if len(cells) != 81 or any(not isinstance(v, int) or not 0 <= v <= 9 for v in cells):
                return self.send_json({"error": "grid must be 81 numbers 0..9"}, 400)
            grid = tuple(cells)
            if not sudoku.is_valid_start(grid):
                return self.send_json({"error": "Invalid puzzle: the givens already break a rule."})
            algos = ["bfs", "backtracking"] if req.get("algo") == "both" else [req.get("algo", "bfs")]
            results = {a: run_limited(sudoku_job, grid, a) for a in algos}
            return self.send_json({"landscape": sudoku_landscape(grid), "results": results})

        if self.path == "/api/latin":
            n = req.get("n")
            if not isinstance(n, int) or not 1 <= n <= 9:
                return self.send_json({"error": "n must be between 1 and 9"}, 400)
            algos = ["iddfs", "backtracking"] if req.get("algo") == "both" else [req.get("algo", "iddfs")]
            results = {a: run_limited(latin_job, n, a) for a in algos}
            return self.send_json({"landscape": latin_landscape(n), "results": results})

        if self.path == "/api/golfers" and req.get("mode") == "max":
            g, s = req.get("g"), req.get("s")
            if not all(isinstance(v, int) for v in (g, s)) or not (1 <= g <= 10 and 2 <= s <= 8 and g * s <= 64):
                return self.send_json({"error": "Use 1-10 groups and 2-8 players per group (at most 64 golfers)."}, 400)
            res = run_limited(golfers_max_job, g, s, limit=150)
            land = golfers_landscape(g, s, max(res.get("best") or 1, 1))
            return self.send_json({"landscape": land, "max": res})

        if self.path == "/api/golfers":
            g, s, w = req.get("g"), req.get("s"), req.get("w")
            if not all(isinstance(v, int) for v in (g, s, w)) or not (1 <= g <= 10 and 1 <= s <= 8 and 1 <= w <= 20 and g * s <= 64):
                return self.send_json({"error": "Use 1-10 groups, 1-8 players per group (at most 64 golfers) and 1-20 weeks."}, 400)
            land = golfers_landscape(g, s, w)
            if land["upper_bound"] is not None and w > land["upper_bound"]:
                return self.send_json({"landscape": land, "impossible": True})
            return self.send_json({"landscape": land, "result": run_limited(golfers_job, g, s, w, limit=60)})

        if self.path == "/api/tree":
            kind = req.get("problem")
            params = req.get("params", {})
            algos = ["bfs", "dfs", "iddfs"] if req.get("algo") == "all" else [req.get("algo", "bfs")]
            depth_limit = req.get("depth_limit")
            if depth_limit is not None and (not isinstance(depth_limit, int) or not 0 <= depth_limit <= 200):
                return self.send_json({"error": "depth limit must be 0-200"}, 400)
            try:
                problem = make_problem(kind, params)
                if kind == "mc" and not (1 <= problem.n <= 8 and 1 <= problem.boat <= 5):
                    raise ValueError("n must be 1-8 and the boat 1-5")
            except (ValueError, KeyError, TypeError) as e:
                return self.send_json({"error": str(e)}, 400)
            land = tree_landscape(kind, problem)
            if not land["solvable"]:
                return self.send_json({"landscape": land, "results": {}})
            results = {a: run_limited(tree_job, kind, params, a, depth_limit) for a in algos}
            return self.send_json({"landscape": land, "results": results})

        self.send_error(404)


def main():
    p = argparse.ArgumentParser(description="Web UI for the uninformed search solvers")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}"
    print(f"Serving on {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
