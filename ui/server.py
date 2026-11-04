"""
Web UI for Detyra 1 - Uninformed Search Techniques
===================================================

Starts a small local web server (standard library only) that serves a page
for the Sudoku (BFS / DFS backtracking) and Latin Square (IDDFS / DFS
backtracking) solvers. The page calls the real solvers from 02_sudoku and
03_latin_square, so the numbers shown are exactly what the CLI prints.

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

import sudoku  # noqa: E402
import latin_square as ls  # noqa: E402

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


# --- run a job in a child process so a slow search can be stopped -------------
def _worker(q, fn, args):
    try:
        q.put(("ok", fn(*args)))
    except Exception as e:  # pragma: no cover - reported to the page
        q.put(("error", str(e)))


def run_limited(fn, *args):
    q = mp.Queue()
    p = mp.Process(target=_worker, args=(q, fn, args), daemon=True)
    p.start()
    try:
        status, value = q.get(timeout=TIME_LIMIT)
    except Exception:
        p.kill()
        return {"timeout": True, "limit": TIME_LIMIT}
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
