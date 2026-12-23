"""
Web UI for Detyra 3 - MiniMax and Alpha-Beta Pruning on a chess endgame
======================================================================

Starts a small local web server (standard library only) with one page:
the board, the search controls and the results. The page calls the same
Python engine as the command line (chess_engine/), so the numbers match.

Usage:
    python3 ui/server.py            # opens http://localhost:8000
    python3 ui/server.py --port 8080 --no-browser
"""

import argparse
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from chess_engine.board import Board, WHITE, ALL_SQUARES, sq_name  # noqa: E402
from chess_engine.evaluation import breakdown  # noqa: E402
from chess_engine.search import search, SearchTimeout  # noqa: E402

INDEX = Path(__file__).resolve().parent / "index.html"
BENCH = ROOT / "results" / "benchmark.json"
ENDGAME = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
TIME_LIMIT = 60  # seconds per search
MAX_DEPTH = {"minimax": 5, "alphabeta": 7, "ordered": 8}
ALGOS = {"minimax": ("minimax", False), "alphabeta": ("alphabeta", False), "ordered": ("alphabeta", True)}


def squares(board):
    """64 entries a8..h1: '' or a piece letter (uppercase = White)."""
    out = []
    for s in ALL_SQUARES:
        p = board.b[s]
        out.append("" if p == 0 else "PNBRQK"[abs(p) - 1] if p > 0 else "pnbrqk"[-p - 1])
    return out


def position(board):
    legal = board.legal_moves()
    outcome = None
    if not legal:
        outcome = "checkmate" if board.in_check() else "stalemate"
    return {
        "fen": board.fen(),
        "squares": squares(board),
        "turn": "white" if board.turn == WHITE else "black",
        "in_check": board.in_check(),
        "outcome": outcome,
        "legal": [{"uci": board.uci(m), "san": board.san(m, legal)} for m in legal],
        "eval": breakdown(board),
    }


def run_search(fen, depth, key):
    board = Board(fen)
    algo, order = ALGOS[key]
    try:
        r = search(board, depth, algo, order, time_limit=TIME_LIMIT)
    except SearchTimeout:
        return {"error": f"stopped after {TIME_LIMIT} s", "key": key, "depth": depth}
    d = r.to_dict(board)
    d["key"] = key
    # board after every move of the PV (for the PV stepper)
    steps = []
    for m in r.pv:
        board.push(m)
        steps.append({"squares": squares(board), "from": sq_name(m[0]), "to": sq_name(m[1])})
    d["pv_steps"] = steps
    return d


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
        if self.path == "/api/benchmark":
            if BENCH.exists():
                return self.send_json(json.loads(BENCH.read_text()))
            return self.send_json({"runs": []})
        if self.path == "/api/start":
            return self.send_json({"fen": ENDGAME, "max_depth": MAX_DEPTH})
        self.send_error(404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "bad request"}, 400)

        try:
            board = Board(req.get("fen") or ENDGAME)
        except (ValueError, IndexError, KeyError) as e:
            return self.send_json({"error": f"invalid FEN: {e}"}, 400)

        if self.path == "/api/position":
            return self.send_json(position(board))

        if self.path == "/api/move":
            try:
                board.push(board.parse_uci(req.get("uci", "")))
            except ValueError as e:
                return self.send_json({"error": str(e)}, 400)
            return self.send_json(position(board))

        if self.path == "/api/search":
            key = req.get("algo", "alphabeta")
            if key not in ALGOS:
                return self.send_json({"error": "unknown algorithm"}, 400)
            try:
                depth = int(req.get("depth", 3))
            except (TypeError, ValueError):
                return self.send_json({"error": "bad depth"}, 400)
            if not 1 <= depth <= MAX_DEPTH[key]:
                return self.send_json({"error": f"depth must be 1-{MAX_DEPTH[key]} for {key}"}, 400)
            if not board.legal_moves():
                return self.send_json({"error": "the game is over in this position"}, 400)
            return self.send_json(run_search(board.fen(), depth, key))

        self.send_error(404)


def main():
    p = argparse.ArgumentParser(description="Web UI for Detyra 3")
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
