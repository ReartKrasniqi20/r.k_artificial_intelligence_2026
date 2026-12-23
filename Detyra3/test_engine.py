"""
Tests for the chess engine
==========================

1. perft: the number of legal move sequences of a given length from known
   positions. These counts are standard references (chessprogramming.org);
   matching them means the move generator handles checks, pins, castling,
   en passant and promotion correctly.
2. Alpha-Beta == MiniMax: on several positions and depths, Alpha-Beta (with
   and without move ordering) must return exactly the MiniMax value, and
   with the same move order also the same best move, while visiting fewer
   or equal nodes.
3. Mate detection: a mate in 1 is found and scored as a mate.

Usage:
    python3 test_engine.py
"""

import time

from chess_engine.board import Board, perft
from chess_engine.search import search
from chess_engine.evaluation import MATE

PERFT = [
    ("start position", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", [20, 400, 8902, 197281]),
    ("Kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862]),
    ("position 3", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238]),
    ("position 4", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467]),
    ("position 5", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379]),
]

SAME = [
    "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1",
    "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 b - - 0 1",
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
    "8/8/4k3/8/2P5/8/4K3/8 b - - 0 1",
]


def main():
    ok = True
    print("perft (legal move generator)")
    for name, fen, expected in PERFT:
        b = Board(fen)
        got = [perft(b, d) for d in range(1, len(expected) + 1)]
        good = got == expected
        ok &= good
        print(f"  {'ok ' if good else 'FAIL'} {name:<20} {got}" + ("" if good else f"  expected {expected}"))
        assert b.fen() == Board(fen).fen(), "push/pop must restore the position"

    print("\nAlpha-Beta returns the MiniMax value")
    for fen in SAME:
        b = Board(fen)
        for depth in (1, 2, 3):
            mm = search(b, depth, "minimax")
            ab = search(b, depth, "alphabeta")
            od = search(b, depth, "alphabeta", order=True)
            good = (mm.score == ab.score == od.score and mm.best == ab.best
                    and ab.nodes <= mm.nodes and od.nodes <= mm.nodes)
            ok &= good
            print(f"  {'ok ' if good else 'FAIL'} depth {depth} {fen[:34]:<34} value {mm.score:>6}  "
                  f"nodes {mm.nodes:>6} / {ab.nodes:>5} / {od.nodes:>5}  best {b.san(mm.best)}")

    print("\nMate in 1")
    b = Board("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1")  # back-rank mate Rd8#
    t = time.perf_counter()
    r = search(b, 3, "alphabeta", order=True)
    good = b.san(r.best) == "Rd8#" and r.score == MATE - 1
    ok &= good
    print(f"  {'ok ' if good else 'FAIL'} best {b.san(r.best)}  score {r.score}  ({time.perf_counter() - t:.2f} s)")

    print("\nall tests passed" if ok else "\nSOME TESTS FAILED")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
