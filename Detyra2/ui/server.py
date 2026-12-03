"""
Web UI for Detyra 2 - Informed Search, CSP, SAT and Metaheuristics
==================================================================

Starts a small local web server (standard library only) that serves one page
for all four tasks: Blocked N-Queens (A*), guest seating (SAT), Killer Sudoku
(CSP) and Torso Decompositions (metaheuristics). The page calls the real
solvers from the task folders, so the numbers shown are exactly what the CLI
prints.

Usage:
    python3 ui/server.py            # opens http://localhost:8000
    python3 ui/server.py --port 8080 --no-browser
"""

import argparse
import json
import math
import multiprocessing as mp
import random
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for d in ("01_blocked_queens", "02_sat_seating", "03_killer_sudoku", "04_torso_decompositions"):
    sys.path.insert(0, str(ROOT / d))

import blocked_queens as bq  # noqa: E402
import sat_seating as sat  # noqa: E402
import killer_sudoku as ks  # noqa: E402
import torso as T  # noqa: E402
import metaheuristics as mh  # noqa: E402

INDEX = Path(__file__).resolve().parent / "index.html"
TIME_LIMIT = 30  # seconds per solver run


# --- Task 1: Blocked N-Queens --------------------------------------------------
def queens_board(req):
    if req.get("instance") is not None:
        name, make = bq.INSTANCES[int(req["instance"])]
        return name, make()
    if req.get("asp"):
        b = bq.Board.from_asp(req["asp"])
        return "custom (ASP)", b
    n = int(req.get("n", 8))
    ratio = float(req.get("ratio", 0.1))
    seed = int(req.get("seed", 1))
    if not (4 <= n <= 30 and 0 <= ratio <= 0.6):
        raise ValueError("n must be 4-30 and the blocked ratio 0-60%")
    return f"{n}x{n}, {ratio:.0%} blocked, seed {seed}", bq.Board.random(n, ratio, seed)


def queens_job(board_n, blocked, key, limit):
    board = bq.Board(board_n, [tuple(b) for b in blocked])
    t = time.perf_counter()
    sol, st = bq.astar(board, key, limit)
    st["time"] = time.perf_counter() - t
    st["solution"] = list(sol) if sol else None
    st["objective"] = bq.objective(board, sol) if sol else None
    st["asp"] = board.to_asp(sol) if sol else None
    return st


def queens_landscape(board):
    n = board.n
    free = n * n - len(board.blocked)
    per_row = [n - sum(1 for c in range(n) if (r, c) in board.blocked) for r in range(n)]
    return {
        "free": free,
        "any_log10": math.log10(math.comb(free, n)) if free >= n else 0,
        "rows_log10": sum(math.log10(k) for k in per_row if k > 0),
        "perm_log10": math.log10(math.factorial(n)),
    }


# --- Task 2: SAT seating ---------------------------------------------------------
def sat_job(seed, forbidden, together, unsat):
    inst = sat.make_instance(forbidden=forbidden, together=together, seed=seed, unsat=unsat)
    cnf, x, counts = sat.encode(inst)
    t = time.perf_counter()
    solver = sat.Solver(cnf.nvars, [list(c) for c in cnf.clauses])
    G, Tn = inst["guests"], inst["tables"]
    model = solver.solve(priority=[x[g][tt] for g in range(G) for tt in range(Tn)])
    elapsed = time.perf_counter() - t
    out = {
        "nvars": cnf.nvars, "nclauses": len(cnf.clauses), "counts": counts,
        "stats": solver.stats, "time": elapsed, "sat": model is not None,
        "men": sum(1 for g in inst["gender"].values() if g == "M"),
        "forbidden": len(inst["forbidden"]), "together": len(inst["together"]),
        "together_pairs": inst["together"][:200], "forbidden_pairs": inst["forbidden"][:2000],
        "gender": [inst["gender"][g] for g in range(G)],
    }
    if model:
        true = set(model)
        seat = {g: tt for g in range(G) for tt in range(Tn) if x[g][tt] in true}
        out["tables"] = [sorted(g for g in range(G) if seat[g] == tt) for tt in range(Tn)]
        out["objective"] = sat.violations(inst, seat)
    return out


# --- Task 3: Killer Sudoku ------------------------------------------------------
def killer_job(text, algo, limit):
    cages = ks.parse(text)
    csp = ks.KillerCSP(cages)
    t = time.perf_counter()
    res = csp.solve(algo, limit)
    return {
        "time": time.perf_counter() - t,
        "nodes": csp.stats["nodes"], "backtracks": csp.stats["backtracks"],
        "status": "limit" if res == "limit" else ("none" if res is None else "solved"),
        "solution": res if isinstance(res, list) else None,
        "objective": ks.objective(cages, res) if isinstance(res, list) else None,
    }


def killer_info(text):
    cages = ks.parse(text)
    csp = ks.KillerCSP(cages)
    dom = csp.initial_domains(True)
    sizes = [len(c) for _, c in cages]
    return {
        "cages": [{"sum": s, "cells": cells} for s, cells in cages],
        "count": len(cages), "min": min(sizes), "max": max(sizes),
        "avg": sum(sizes) / len(sizes),
        "naive_log10": 81 * math.log10(9),
        "pruned_log10": sum(math.log10(ks.popcount(m)) for m in dom),
    }


# --- Task 4: Torso -----------------------------------------------------------------
def torso_job(graph, algo, seconds):
    n, adj = T.load_graph(graph)
    rng_seed = 1
    phases = ["greedy", "builder", "grasp", "ig"] if algo == "all" else [algo]
    shared = mh.Archive(n)
    rows = []
    for name in phases:
        archive = shared if algo == "all" else mh.Archive(n)
        t = time.time()
        mh.ALGOS[name](adj, archive, seconds, random.Random(rng_seed), lambda s: None)
        rows.append({"algo": name, "hv": archive.hv20(), "front": len(archive.best),
                     "time": time.time() - t})
    xs = shared.decision_vectors() if algo == "all" else archive.decision_vectors()
    pts = [list(T.fitness(adj, x)) for x in xs]
    all_pts = sorted([list(p) for p in (shared if algo == "all" else archive).points()])
    return {"n": n, "m": sum(len(s) for s in adj) // 2, "rows": rows,
            "hv": T.hypervolume([tuple(p) for p in pts], n), "points": sorted(pts),
            "archive": all_pts}


# --- process with a time limit ----------------------------------------------------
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
        pass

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
            return
        if self.path == "/api/presets":
            return self.send_json({
                "queens": [name for name, _ in bq.INSTANCES],
                "heuristics": {k: {"label": v[0], "admissible": v[2]}
                               for k, v in bq.HEURISTICS.items()},
                "killer": {k: v.strip() for k, v in ks.PUZZLES.items() if v.strip()},
            })
        self.send_error(404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "bad request"}, 400)

        if self.path == "/api/queens":
            try:
                name, board = queens_board(req)
            except (ValueError, KeyError, IndexError, TypeError) as e:
                return self.send_json({"error": str(e)}, 400)
            keys = [k for k in req.get("heuristics", list(bq.HEURISTICS)) if k in bq.HEURISTICS]
            limit = min(int(req.get("limit", 50_000)), 300_000)
            blocked = sorted(board.blocked)
            results = {k: run_limited(queens_job, board.n, blocked, k, limit) for k in keys}
            return self.send_json({"name": name, "n": board.n, "blocked": blocked,
                                   "landscape": queens_landscape(board), "results": results})

        if self.path == "/api/sat":
            try:
                seed = int(req.get("seed", 1))
                forbidden = int(req.get("forbidden", 250))
                together = int(req.get("together", 30))
                if not (0 <= forbidden <= 1500 and 0 <= together <= 150):
                    raise ValueError("forbidden 0-1500, together 0-150")
            except (ValueError, TypeError) as e:
                return self.send_json({"error": str(e)}, 400)
            return self.send_json(run_limited(sat_job, seed, forbidden, together,
                                              bool(req.get("unsat")), limit=60))

        if self.path == "/api/killer":
            text = req.get("text") or ks.PUZZLES.get(req.get("level", "easy"), "")
            try:
                info = killer_info(text)
            except (ValueError, KeyError, IndexError) as e:
                return self.send_json({"error": str(e)}, 400)
            algos = [a for a in req.get("algos", ["prop"]) if a in ks.ALGOS]
            limit = min(int(req.get("limit", 200_000)), 1_000_000)
            results = {a: run_limited(killer_job, text, a, limit) for a in algos}
            return self.send_json({"info": info, "results": results})

        if self.path == "/api/torso":
            graph = req.get("graph", "easy")
            algo = req.get("algo", "all")
            seconds = float(req.get("seconds", 10))
            if graph not in ("easy", "medium", "hard") or (algo not in mh.ALGOS and algo != "all"):
                return self.send_json({"error": "unknown graph or algorithm"}, 400)
            seconds = max(1.0, min(seconds, 120.0))
            phases = 4 if algo == "all" else 1
            return self.send_json(run_limited(torso_job, graph, algo, seconds,
                                              limit=phases * seconds * 3 + 120))

        self.send_error(404)


def main():
    p = argparse.ArgumentParser(description="Web UI for Detyra 2")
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
