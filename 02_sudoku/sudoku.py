"""
Task 2 - Sudoku Solver
======================

Solve a 9x9 Sudoku: fill the empty cells with 1..9 so that every row,
every column and every 3x3 box contains each digit exactly once.

Two uninformed search algorithms are implemented:

  * bfs          - Breadth-First Search (main algorithm). Children that break
                   a Sudoku rule are never added to the queue, so dead branches
                   are cut off ("backtracking"-style pruning).
  * backtracking - Depth-First Search with backtracking (for comparison).

Both expand the empty cell with the fewest legal digits first (so the tree
stays narrow) and try the digits in increasing order.

Usage:
    python3 sudoku.py                    # solve easy, medium and hard
    python3 sudoku.py --level hard
    python3 sudoku.py --puzzle "530070000600195000..."   (81 chars, 0 or . = empty)
    python3 sudoku.py --algo both
"""

import argparse
import time
from collections import deque

# Three built-in puzzles (0 = empty cell), read row by row.
PUZZLES = {
    # Classic example puzzle from Wikipedia's "Sudoku" article - 30 givens.
    "easy": "530070000600195000098000060800060003400803001"
            "700020006060000280000419005000080079",
    # 28 givens; needs a few guesses.
    "medium": "000000907000420180000705026100904000050000040"
              "000507009920108000034059000507000000",
    # "World's hardest Sudoku" by Arto Inkala (2012) - 21 givens.
    "hard": "800000000003600000070090200050007000000045700"
            "000100030001000068008500010090000400",
}

DIGITS = range(1, 10)


def parse(text):
    text = "".join(ch for ch in text if ch in "0123456789.")
    if len(text) != 81:
        raise ValueError(f"puzzle must have 81 cells, got {len(text)}")
    return tuple(0 if ch == "." else int(ch) for ch in text)


def box_of(i):
    r, c = divmod(i, 9)
    return (r // 3) * 3 + c // 3


def candidates(grid, i):
    """Digits that can legally go into empty cell i (the cell's domain)."""
    r, c = divmod(i, 9)
    b = box_of(i)
    used = set()
    for j in range(81):
        v = grid[j]
        if v and (j // 9 == r or j % 9 == c or box_of(j) == b):
            used.add(v)
    return [d for d in DIGITS if d not in used]


def pick_cell(grid):
    """Return (cell, its legal digits) for the empty cell with the fewest
    options, or (None, None) if the grid is full."""
    best, best_cands = None, None
    for i in range(81):
        if grid[i] == 0:
            cands = candidates(grid, i)
            if best is None or len(cands) < len(best_cands):
                best, best_cands = i, cands
                if len(cands) <= 1:
                    break  # cannot do better (0 = dead end, 1 = forced)
    return best, best_cands


def is_valid_start(grid):
    """The givens must not already break a rule."""
    for i in range(81):
        if grid[i]:
            v = grid[i]
            tmp = list(grid)
            tmp[i] = 0
            if v not in candidates(tmp, i):
                return False
    return True


# --- BFS ---------------------------------------------------------------------
def solve_bfs(start, stats):
    """Breadth-first search over partial grids.

    Each node is a grid; its children are the grids obtained by filling the
    chosen empty cell with each legal digit. The queue (FIFO) makes the search
    explore level by level: all grids with k filled cells before any with k+1.
    """
    queue = deque([start])
    stats["max_frontier"] = 1
    while queue:
        grid = queue.popleft()
        stats["expanded"] += 1
        cell, cands = pick_cell(grid)
        if cell is None:
            return grid  # no empty cells left -> goal
        for d in cands:  # an empty candidate list = dead end, node is dropped
            child = list(grid)
            child[cell] = d
            queue.append(tuple(child))
            stats["generated"] += 1
        stats["max_frontier"] = max(stats["max_frontier"], len(queue))
    return None


# --- DFS backtracking (comparison) -------------------------------------------
def solve_backtracking(grid, stats):
    grid = list(grid)

    def dfs():
        stats["expanded"] += 1
        cell, cands = pick_cell(grid)
        if cell is None:
            return True
        for d in cands:
            stats["generated"] += 1
            grid[cell] = d
            if dfs():
                return True
            grid[cell] = 0  # backtrack
        return False

    return tuple(grid) if dfs() else None


# --- objective function ------------------------------------------------------
def objective(grid):
    """Number of constraint violations in a (full) grid.

    For each of the 27 units (9 rows, 9 columns, 9 boxes) count how many
    digits are missing: 9 - #distinct digits. f = 0  <=>  solved Sudoku.
    """
    units = []
    for k in range(9):
        units.append([grid[k * 9 + c] for c in range(9)])          # row
        units.append([grid[r * 9 + k] for r in range(9)])          # column
        br, bc = (k // 3) * 3, (k % 3) * 3
        units.append([grid[(br + r) * 9 + bc + c]                  # box
                      for r in range(3) for c in range(3)])
    return sum(9 - len(set(u) - {0}) for u in units)


# --- landscape -----------------------------------------------------------------
def landscape(grid):
    empty = grid.count(0)
    domain_product = 1
    for i in range(81):
        if grid[i] == 0:
            domain_product *= len(candidates(grid, i))
    print(f"  givens: {81 - empty}, empty cells: {empty}")
    print(f"  naive search space    9^{empty} = {9 ** empty:.3e}")
    print(f"  after removing digits that clash with the givens"
          f" (product of domain sizes) = {domain_product:.3e}")


def show(grid):
    for r in range(9):
        if r and r % 3 == 0:
            print("  ------+-------+------")
        row = ""
        for c in range(9):
            if c and c % 3 == 0:
                row += "| "
            v = grid[r * 9 + c]
            row += (str(v) if v else ".") + " "
        print("  " + row.rstrip())


def run(name, grid, algos):
    print(f"\n========== {name} ==========")
    show(grid)
    if not is_valid_start(grid):
        print("  invalid puzzle: the givens already break a rule")
        return
    landscape(grid)
    for algo in algos:
        stats = {"expanded": 0, "generated": 0}
        t = time.perf_counter()
        solved = solve_bfs(grid, stats) if algo == "bfs" else solve_backtracking(grid, stats)
        t = time.perf_counter() - t
        label = "BFS" if algo == "bfs" else "DFS backtracking"
        extra = f", max queue size {stats['max_frontier']:,}" if algo == "bfs" else ""
        print(f"\n  {label}: {'solved' if solved else 'no solution'} in {t:.3f}s"
              f" - {stats['expanded']:,} nodes expanded,"
              f" {stats['generated']:,} generated{extra}")
    if solved:
        show(solved)
        print(f"  objective f = {objective(solved)} (0 = valid solution)")


def main():
    p = argparse.ArgumentParser(description="Sudoku solver via BFS / backtracking")
    p.add_argument("--level", choices=list(PUZZLES) + ["all"], default="all")
    p.add_argument("--puzzle", help="your own puzzle: 81 chars, 0 or . for empty")
    p.add_argument("--algo", choices=["bfs", "backtracking", "both"], default="bfs")
    args = p.parse_args()

    algos = ["bfs", "backtracking"] if args.algo == "both" else [args.algo]
    if args.puzzle:
        try:
            grid = parse(args.puzzle)
        except ValueError as e:
            p.error(str(e))
        run("custom", grid, algos)
        return
    levels = PUZZLES if args.level == "all" else [args.level]
    for lvl in levels:
        run(lvl, parse(PUZZLES[lvl]), algos)


if __name__ == "__main__":
    main()
