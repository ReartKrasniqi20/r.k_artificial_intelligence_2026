"""
Detyra 3 - MiniMax with Alpha-Beta Pruning on a chess endgame
=============================================================

Analyses one position with MiniMax and/or Alpha-Beta and prints, for every
algorithm and depth: best move, evaluation score, principal variation (PV),
nodes explored and execution time.

Usage:
    python3 minimax_chess.py                         # the assignment position, both sides, depth 4, all algorithms
    python3 minimax_chess.py --side white --depth 3
    python3 minimax_chess.py --algo alphabeta --depth 6 --side black
    python3 minimax_chess.py --fen "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1" --depth 3
    python3 minimax_chess.py --eval                  # explain the evaluation of the position
"""

import argparse

from chess_engine.board import Board, WHITE
from chess_engine.evaluation import breakdown
from chess_engine.search import search

ENDGAME = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"

ALGOS = {
    "minimax": ("minimax", False),
    "alphabeta": ("alphabeta", False),
    "ordered": ("alphabeta", True),
}


def with_side(fen, side):
    parts = fen.split()
    parts[1] = side
    return " ".join(parts)


def print_eval(board):
    bd = breakdown(board)
    print(f"Static evaluation (centipawns, + = White better), game phase {bd['phase']}/24")
    print(f"  {'term':<10} {'White':>7} {'Black':>7} {'diff':>7}")
    for k, t in bd["terms"].items():
        print(f"  {k:<10} {t['white']:>7} {t['black']:>7} {t['diff']:>+7}")
    print(f"  {'total':<10} {'':>7} {'':>7} {bd['total']:>+7}")


def main():
    p = argparse.ArgumentParser(description="MiniMax / Alpha-Beta chess analysis")
    p.add_argument("--fen", default=ENDGAME)
    p.add_argument("--side", choices=["white", "black", "both", "fen"], default="both",
                   help="side to move (default both: the assignment's two scenarios)")
    p.add_argument("--depth", type=int, default=4, help="search depth in plies")
    p.add_argument("--algo", choices=list(ALGOS) + ["all"], default="all",
                   help="minimax, alphabeta, ordered (alpha-beta + move ordering) or all")
    p.add_argument("--eval", action="store_true", help="also print the evaluation breakdown")
    args = p.parse_args()

    if args.side == "fen":
        fens = [args.fen]
    else:
        sides = ["w", "b"] if args.side == "both" else [args.side[0]]
        fens = [with_side(args.fen, s) for s in sides]
    algos = list(ALGOS) if args.algo == "all" else [args.algo]

    for fen in fens:
        board = Board(fen)
        side = "White" if board.turn == WHITE else "Black"
        print("=" * 78)
        print(f"{side} to move   FEN: {board.fen()}")
        print(board)
        outcome = board.outcome()
        if outcome:
            print(f"Game over: {outcome}")
            continue
        if args.eval:
            print_eval(board)
        print()
        print(f"{'algorithm':<22} {'best':<8} {'score':>8} {'nodes':>10} {'time ms':>10}  PV")
        for a in algos:
            algo, order = ALGOS[a]
            r = search(board, args.depth, algo, order).to_dict(board)
            print(f"{r['algorithm']:<22} {r['best_move']:<8} {r['score_text']:>8} "
                  f"{r['nodes']:>10,} {r['time_ms']:>10,.1f}  {r['pv_text']}")
        print()


if __name__ == "__main__":
    main()
