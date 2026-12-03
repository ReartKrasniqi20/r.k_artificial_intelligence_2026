"""
Task 1 - Blocked N-Queens with A*
=================================

Place N queens on an N x N board so that no two queens share a row, a column
or a diagonal, and no queen stands on a blocked square.
Problem: https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml

Search model (one queen per row, rows filled top to bottom):
  state      : (c_0, ..., c_{k-1}) - column of the queen in rows 0..k-1
  action     : put a queen in row k on a free square (not blocked, not
               attacked by the queens already placed)
  goal       : k = N
  path cost  : 1 per queen, so every solution costs exactly N

A* expands the node with the smallest f = g + h (g = queens placed).
Ties are broken in favour of deeper nodes, then (h5 only) by the smaller
constrainedness h3, then by the order of insertion.

Heuristics (h estimates the remaining cost = queens still to place):
  h0  zero          h = 0                      (A* = uniform cost / BFS)
  h1  remaining     h = N - k                  (relaxation: queens never attack)
  h2  dead rows     h = inf if a remaining row has no free square, else N - k
  h3  constrained   h = sum over remaining rows of N / free(r)   (inf if 0)
  h4  matching      h = inf if the remaining rows cannot even be matched to
                    distinct free columns (bipartite matching that ignores
                    diagonals), else N - k                   (proposed, admissible)
  h5  matching+h3   h4 as f-value, h3 only to break ties     (proposed, admissible)

Usage:
    python3 blocked_queens.py                         # all built-in instances
    python3 blocked_queens.py --n 12 --blocked 0.15 --seed 3
    python3 blocked_queens.py --file instance.lp      # ASP format: num(1..N). block(i,j).
    python3 blocked_queens.py --heuristics h1,h4,h5 --limit 200000
"""

import argparse
import heapq
import itertools
import random
import re
import time

INF = float("inf")


# --- instances ----------------------------------------------------------------
class Board:
    def __init__(self, n, blocked):
        self.n = n
        self.blocked = set(blocked)  # 0-based (row, col)

    @staticmethod
    def from_asp(text):
        """Read the ASP competition format, e.g.
        num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3)."""
        nums = [int(x) for x in re.findall(r"num\(\s*(\d+)\s*\)", text)]
        blocks = [(int(a) - 1, int(b) - 1)
                  for a, b in re.findall(r"block\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)]
        return Board(max(nums), blocks)

    @staticmethod
    def random(n, ratio, seed):
        rng = random.Random(seed)
        cells = [(r, c) for r in range(n) for c in range(n)]
        return Board(n, rng.sample(cells, int(ratio * n * n)))

    def to_asp(self, solution):
        return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(solution))


# The example from the competition page (1-based block(1,1), block(2,2), block(4,3)).
EXAMPLE = "num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3)."

INSTANCES = [
    ("asp-example 4x4", lambda: Board.from_asp(EXAMPLE)),
    ("8x8, 10% blocked", lambda: Board.random(8, 0.10, 1)),
    ("10x10, 15% blocked", lambda: Board.random(10, 0.15, 2)),
    ("12x12, 15% blocked", lambda: Board.random(12, 0.15, 3)),
    ("16x16, 10% blocked", lambda: Board.random(16, 0.10, 4)),
    ("20x20, 10% blocked", lambda: Board.random(20, 0.10, 5)),
    ("8x8, 30% blocked", lambda: Board.random(8, 0.30, 10)),
]


# --- state helpers ------------------------------------------------------------
def free_cols(board, state, row):
    """Columns where a queen may go in `row`, given the queens in `state`."""
    out = []
    for c in range(board.n):
        if (row, c) in board.blocked:
            continue
        ok = True
        for r, qc in enumerate(state):
            if qc == c or abs(qc - c) == row - r:
                ok = False
                break
        if ok:
            out.append(c)
    return out


def remaining_domains(board, state):
    return [free_cols(board, state, r) for r in range(len(state), board.n)]


def max_matching(domains):
    """Size of a maximum matching rows -> distinct columns (Kuhn's algorithm)."""
    match_col = {}

    def augment(i, seen):
        for c in domains[i]:
            if c in seen:
                continue
            seen.add(c)
            if c not in match_col or augment(match_col[c], seen):
                match_col[c] = i
                return True
        return False

    return sum(1 for i in range(len(domains)) if augment(i, set()))


# --- heuristics ---------------------------------------------------------------
def h_zero(board, state, doms):
    return 0


def h_remaining(board, state, doms):
    return board.n - len(state)


def h_dead_rows(board, state, doms):
    if any(len(d) == 0 for d in doms):
        return INF
    return board.n - len(state)


def h_constrained(board, state, doms):
    total = 0.0
    for d in doms:
        if not d:
            return INF
        total += board.n / len(d)
    return total


def h_matching(board, state, doms):
    if any(len(d) == 0 for d in doms):
        return INF
    if max_matching(doms) < len(doms):
        return INF
    return board.n - len(state)


HEURISTICS = {
    "h0": ("zero", h_zero, True),
    "h1": ("remaining queens", h_remaining, True),
    "h2": ("dead rows", h_dead_rows, True),
    "h3": ("constrainedness", h_constrained, False),
    "h4": ("matching", h_matching, True),
    "h5": ("matching + tie-break h3", h_matching, True),
}


# --- A* -----------------------------------------------------------------------
def astar(board, key, limit):
    """A* over partial placements. Returns (solution or None, stats)."""
    _, h, _ = HEURISTICS[key]
    tie_h3 = key == "h5"
    stats = {"expanded": 0, "generated": 1, "max_frontier": 1, "pruned": 0}
    counter = itertools.count()
    start = ()
    doms = remaining_domains(board, start)
    h0 = h(board, start, doms)
    if h0 == INF:
        return None, stats
    tie = h_constrained(board, start, doms) if tie_h3 else 0
    frontier = [(h0, 0, tie, next(counter), start)]
    while frontier:
        f, neg_g, _, _, state = heapq.heappop(frontier)
        if len(state) == board.n:
            return state, stats  # goal test when the node is expanded
        stats["expanded"] += 1
        if stats["expanded"] > limit:
            stats["limit"] = True
            return None, stats
        row = len(state)
        for c in free_cols(board, state, row):
            child = state + (c,)
            doms = remaining_domains(board, child)
            hc = h(board, child, doms)
            if hc == INF:  # proved dead end: never enters the frontier
                stats["pruned"] += 1
                continue
            g = len(child)
            tie = h_constrained(board, child, doms) if tie_h3 else 0
            heapq.heappush(frontier, (g + hc, -g, tie, next(counter), child))
            stats["generated"] += 1
        stats["max_frontier"] = max(stats["max_frontier"], len(frontier))
    return None, stats


# --- checks, objective, landscape -----------------------------------------------
def objective(board, solution):
    """Number of violated constraints (0 = valid solution):
    attacking pairs + queens on blocked squares + missing queens."""
    q = list(enumerate(solution))
    attacks = sum(1 for (r1, c1), (r2, c2) in itertools.combinations(q, 2)
                  if c1 == c2 or abs(c1 - c2) == abs(r1 - r2))
    on_block = sum(1 for p in q if p in board.blocked)
    return attacks + on_block + (board.n - len(q))


def landscape(board):
    n = board.n
    free = n * n - len(board.blocked)
    per_row = [n - sum(1 for c in range(n) if (r, c) in board.blocked) for r in range(n)]
    one_per_row = 1
    for k in per_row:
        one_per_row *= k
    print(f"  board {n}x{n}, {len(board.blocked)} blocked, {free} free squares")
    print(f"  any N free squares   C({free},{n}) = {comb(free, n):.3e}")
    print(f"  one queen per row    prod(free per row) = {one_per_row:.3e}")
    print(f"  permutations (rows+cols distinct)  {n}! = {factorial(n):.3e}")


def comb(a, b):
    from math import comb as c
    return c(a, b)


def factorial(n):
    from math import factorial as f
    return f(n)


def show(board, solution):
    for r in range(board.n):
        row = []
        for c in range(board.n):
            if solution and r < len(solution) and solution[r] == c:
                row.append("Q")
            elif (r, c) in board.blocked:
                row.append("#")
            else:
                row.append(".")
        print("    " + " ".join(row))


def run(name, board, keys, limit, quiet=False):
    print(f"\n========== {name} ==========")
    landscape(board)
    if not quiet and board.n <= 12:
        show(board, None)
    print(f"\n  {'heuristic':<28} {'admissible':>10} {'expanded':>10} {'generated':>10}"
          f" {'pruned':>9} {'max frontier':>13} {'time':>8}")
    best = None
    rows = []
    for key in keys:
        label, _, adm = HEURISTICS[key]
        t = time.perf_counter()
        sol, st = astar(board, key, limit)
        t = time.perf_counter() - t
        status = "" if sol else ("  (node limit)" if st.get("limit") else "  (no solution)")
        print(f"  {key + ' ' + label:<28} {'yes' if adm else 'no':>10} {st['expanded']:>10,}"
              f" {st['generated']:>10,} {st['pruned']:>9,} {st['max_frontier']:>13,}"
              f" {t:>7.3f}s{status}")
        rows.append((key, st, t, sol))
        if sol and best is None:
            best = sol
    if best:
        print(f"\n  solution: {board.to_asp(best)}")
        print(f"  objective f = {objective(board, best)} (0 = valid)")
        show(board, best)
    return rows


def main():
    p = argparse.ArgumentParser(description="Blocked N-Queens with A*")
    p.add_argument("--file", help="instance in ASP format (num/1, block/2)")
    p.add_argument("--n", type=int, help="random instance: board size")
    p.add_argument("--blocked", type=float, default=0.1, help="random: blocked ratio")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--heuristics", default="h0,h1,h2,h3,h4,h5")
    p.add_argument("--limit", type=int, default=50_000, help="max expanded nodes")
    args = p.parse_args()
    keys = [k.strip() for k in args.heuristics.split(",")]
    for k in keys:
        if k not in HEURISTICS:
            p.error(f"unknown heuristic {k}")
    if args.file:
        with open(args.file) as fh:
            run(args.file, Board.from_asp(fh.read()), keys, args.limit)
    elif args.n:
        run(f"{args.n}x{args.n}, {args.blocked:.0%} blocked, seed {args.seed}",
            Board.random(args.n, args.blocked, args.seed), keys, args.limit)
    else:
        for name, make in INSTANCES:
            run(name, make(), keys, args.limit)


if __name__ == "__main__":
    main()
