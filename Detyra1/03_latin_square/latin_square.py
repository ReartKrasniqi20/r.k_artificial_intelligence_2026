"""
Task 3 - Latin Square
=====================

Build an n x n grid filled with the numbers 1..n so that every number
appears exactly once in each row and exactly once in each column.

Two uninformed search algorithms are implemented:

  * IDDFS        - Iterative Deepening Depth-First Search (main algorithm).
  * backtracking - plain Depth-First Search with backtracking (for comparison).

Both fill the grid one cell at a time (row by row, left to right).
Depth of a node in the search tree = number of cells filled so far,
so a complete Latin square is always found at depth n*n.

Usage:
    python3 latin_square.py 5
    python3 latin_square.py 6 --algo backtracking
    python3 latin_square.py 4 --algo both
"""

import argparse
import math
import time

FOUND, CUTOFF, FAILURE = "found", "cutoff", "failure"


class LatinSquare:
    """Search state: a partially filled grid plus fast lookup of used numbers."""

    def __init__(self, n):
        self.n = n
        self.grid = [[0] * n for _ in range(n)]
        # row_used[r] / col_used[c] hold the numbers already placed there.
        self.row_used = [set() for _ in range(n)]
        self.col_used = [set() for _ in range(n)]
        # Variables in the order we assign them: (0,0), (0,1), ..., (n-1,n-1).
        self.cells = [(r, c) for r in range(n) for c in range(n)]
        self.nodes = 0  # number of nodes generated (statistics)

    # --- constraint check -------------------------------------------------
    def can_place(self, r, c, v):
        return v not in self.row_used[r] and v not in self.col_used[c]

    def place(self, r, c, v):
        self.grid[r][c] = v
        self.row_used[r].add(v)
        self.col_used[c].add(v)

    def remove(self, r, c, v):  # the "backtrack" step
        self.grid[r][c] = 0
        self.row_used[r].discard(v)
        self.col_used[c].discard(v)

    # --- IDDFS --------------------------------------------------------------
    def depth_limited(self, depth, limit):
        """Depth-limited DFS with backtracking.

        Returns FOUND if a full square was built, CUTOFF if the depth limit
        stopped us somewhere (a deeper search might succeed), FAILURE if the
        whole subtree was explored without hitting the limit (no solution here).
        """
        if depth == len(self.cells):
            return FOUND  # every cell filled -> goal
        if depth == limit:
            return CUTOFF
        r, c = self.cells[depth]
        cutoff_happened = False
        for v in range(1, self.n + 1):
            if self.can_place(r, c, v):  # prune children that break a rule
                self.nodes += 1
                self.place(r, c, v)
                result = self.depth_limited(depth + 1, limit)
                if result == FOUND:
                    return FOUND
                if result == CUTOFF:
                    cutoff_happened = True
                self.remove(r, c, v)  # backtrack
        return CUTOFF if cutoff_happened else FAILURE

    def solve_iddfs(self, verbose=False):
        """Run depth-limited search with limit 0, 1, 2, ... until solved."""
        for limit in range(len(self.cells) + 1):
            before = self.nodes
            result = self.depth_limited(0, limit)
            if verbose:
                print(f"  limit {limit:3d}: {self.nodes - before:>10,} nodes -> {result}")
            if result == FOUND:
                return True
            if result == FAILURE:
                return False  # tree exhausted, no solution exists
        return False

    # --- plain DFS backtracking (for comparison) ----------------------------
    def solve_backtracking(self, depth=0):
        if depth == len(self.cells):
            return True
        r, c = self.cells[depth]
        for v in range(1, self.n + 1):
            if self.can_place(r, c, v):
                self.nodes += 1
                self.place(r, c, v)
                if self.solve_backtracking(depth + 1):
                    return True
                self.remove(r, c, v)
        return False


# --- objective function ------------------------------------------------------
def objective(grid):
    """Number of constraint violations: duplicate values in rows + in columns.

    f(grid) = sum over rows (n - #distinct values)
            + sum over columns (n - #distinct values)
    A grid is a Latin square exactly when f(grid) == 0.
    """
    n = len(grid)
    rows = sum(n - len(set(row)) for row in grid)
    cols = sum(n - len(set(grid[r][c] for r in range(n))) for c in range(n))
    return rows + cols


# --- landscape -----------------------------------------------------------------
KNOWN_LATIN_SQUARES = {1: 1, 2: 2, 3: 12, 4: 576, 5: 161280, 6: 812851200,
                       7: 61479419904000, 8: 108776032459082956800}


def landscape(n):
    print(f"Search space (landscape) for n = {n}:")
    print(f"  any value in any cell        n^(n^2)  = {n}^{n*n} = {n ** (n * n):.3e}")
    print(f"  every row a permutation      (n!)^n   = {math.factorial(n) ** n:.3e}")
    if n in KNOWN_LATIN_SQUARES:
        print(f"  actual Latin squares (known)          = {KNOWN_LATIN_SQUARES[n]:,}")


def print_grid(grid):
    width = len(str(len(grid)))
    for row in grid:
        print("  " + " ".join(str(v).rjust(width) for v in row))


def run(n, algo, verbose):
    s = LatinSquare(n)
    start = time.perf_counter()
    ok = s.solve_iddfs(verbose) if algo == "iddfs" else s.solve_backtracking()
    elapsed = time.perf_counter() - start
    name = "IDDFS" if algo == "iddfs" else "DFS backtracking"
    print(f"\n{name}: {'solved' if ok else 'no solution'} "
          f"in {elapsed:.3f}s, {s.nodes:,} nodes generated")
    if ok:
        print_grid(s.grid)
        print(f"  objective f = {objective(s.grid)} (0 = valid Latin square)")


def main():
    p = argparse.ArgumentParser(description="Latin square via IDDFS / backtracking")
    p.add_argument("n", type=int, help="size of the square (e.g. 5)")
    p.add_argument("--algo", choices=["iddfs", "backtracking", "both"], default="iddfs")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="show the node count of every IDDFS iteration")
    args = p.parse_args()
    if args.n < 1:
        p.error("n must be >= 1")

    landscape(args.n)
    if args.n >= 6 and args.algo in ("iddfs", "both"):
        print("\nWARNING: IDDFS must exhaust every depth below n*n before it can"
              " reach a solution;\n         for n >= 6 this takes far too long."
              " Use --algo backtracking for big n.")
    algos = ["iddfs", "backtracking"] if args.algo == "both" else [args.algo]
    for a in algos:
        run(args.n, a, args.verbose)


if __name__ == "__main__":
    main()
