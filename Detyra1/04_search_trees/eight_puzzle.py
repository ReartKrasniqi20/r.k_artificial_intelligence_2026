"""
8-Puzzle - search tree construction
===================================

A 3x3 board with tiles 1..8 and one blank (0). A move slides a tile next to
the blank into it (we name the move by the direction the blank goes).
Goal:
    1 2 3
    4 5 6
    7 8 _

Usage:
    python3 eight_puzzle.py                     # medium start, BFS
    python3 eight_puzzle.py --start 123405786 --algo iddfs
    python3 eight_puzzle.py --level hard --algo all --tree-depth 2
"""

import argparse
import math

from search_tree import solve, print_tree, report

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)
LEVELS = {
    "easy": "123405786",     # 2 moves
    "medium": "413726580",   # 8 moves
    "hard": "150463278",     # 14 moves
    "hardest": "867254301",  # 31 moves, the maximum for the 8-puzzle
}
MOVES = {"Up": -3, "Down": 3, "Left": -1, "Right": 1}


class EightPuzzle:
    def __init__(self, start):
        self.start = tuple(start)

    def initial(self):
        return self.start

    def is_goal(self, state):
        return state == GOAL

    def key(self, state):
        return state

    def successors(self, state):
        b = state.index(0)
        r, c = divmod(b, 3)
        out = []
        for name, d in MOVES.items():
            if (name == "Up" and r == 0) or (name == "Down" and r == 2) \
                    or (name == "Left" and c == 0) or (name == "Right" and c == 2):
                continue
            s = list(state)
            s[b], s[b + d] = s[b + d], s[b]
            out.append((name, tuple(s)))
        return out

    def show(self, state):
        t = "".join(str(v) for v in state)
        return f"{t[:3]}/{t[3:6]}/{t[6:]}"


def parse(text):
    digits = [int(ch) for ch in text if ch.isdigit()]
    if sorted(digits) != list(range(9)):
        raise ValueError("start must contain each digit 0..8 exactly once (0 = blank)")
    return tuple(digits)


def solvable(state):
    """A 3x3 position can reach the goal only if its tiles have an even number
    of inversions (pairs in the wrong order, ignoring the blank)."""
    tiles = [v for v in state if v]
    inv = sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])
    return inv % 2 == 0


def objective(state):
    """Number of misplaced tiles (blank not counted). f = 0 <=> goal."""
    return sum(1 for i, v in enumerate(state) if v and v != GOAL[i])


def landscape():
    return {"arrangements": math.factorial(9), "reachable": math.factorial(9) // 2,
            "branching": "2 to 4 (about 2.67 on average)", "max_depth": 31}


def show_board(state):
    for r in range(3):
        print("    " + " ".join(str(v) if v else "_" for v in state[r * 3:r * 3 + 3]))


def main():
    p = argparse.ArgumentParser(description="8-puzzle search tree (BFS / DFS / IDDFS)")
    p.add_argument("--level", choices=LEVELS, default="medium")
    p.add_argument("--start", help="9 digits row by row, 0 = blank (e.g. 123405786)")
    p.add_argument("--algo", choices=["bfs", "dfs", "iddfs", "all"], default="bfs")
    p.add_argument("--depth-limit", type=int, help="depth limit for DFS / max depth for IDDFS")
    p.add_argument("--tree-depth", type=int, default=2, help="levels of the tree to print")
    p.add_argument("--time-limit", type=float, default=60)
    args = p.parse_args()

    try:
        start = parse(args.start or LEVELS[args.level])
    except ValueError as e:
        p.error(str(e))
    print("Start:"); show_board(start)
    L = landscape()
    print(f"Landscape: {L['arrangements']:,} arrangements, {L['reachable']:,} reachable from any start,"
          f" branching factor {L['branching']}, every position solvable in <= {L['max_depth']} moves")
    if not solvable(start):
        print("This start is not solvable (odd number of inversions).")
        return

    algos = ["bfs", "dfs", "iddfs"] if args.algo == "all" else [args.algo]
    for a in algos:
        res = solve(EightPuzzle(start), a, args.time_limit, depth_limit=args.depth_limit)
        report(None, res, a.upper())
        if res["solved"]:
            moves = [s["action"] for s in res["path"][1:]]
            shown = " ".join(moves) if len(moves) <= 40 else " ".join(moves[:40]) + " ..."
            print(f"  solution: {len(moves)} moves: {shown}")
            print(f"  objective f (misplaced tiles) at the end = {objective(parse(res['path'][-1]['state']))}")
        print(f"  search tree (first {args.tree_depth} levels, #k = k-th node expanded):")
        print_tree(res["tree"], args.tree_depth)


if __name__ == "__main__":
    main()
