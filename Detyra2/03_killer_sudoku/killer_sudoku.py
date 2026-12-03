"""
Task 3 - Killer Sudoku with Constraint Programming (CSP)
========================================================

Killer Sudoku: an empty 9x9 grid is divided into cages (groups of cells with
a target sum). Fill 1..9 so that
  * every row, column and 3x3 box contains 1..9 exactly once,
  * the digits in a cage add up to the cage's sum,
  * a digit appears at most once in a cage.

CSP model
  variables   : X_i, one per cell, i = 0..80
  domains     : D_i = {1..9}
  constraints : AllDifferent(row), AllDifferent(column), AllDifferent(box)
                AllDifferent(cage) and Sum(cage) = target       for every cage

Solvers (same model, more and more constraint reasoning):
  bt    - chronological backtracking: a value is tried only if it does not
          clash with values already assigned (static cell order)
  fc    - forward checking: after an assignment the value is removed from the
          domains of all peers; a cage keeps only values that still fit its
          sum (bounds); an empty domain -> backtrack immediately
  mrv   - forward checking + MRV (cell with the smallest domain first)
  prop  - MRV + full constraint propagation to a fixpoint: cage
          combinations (only digit sets of the right size and sum survive),
          naked singles and hidden singles in every unit

Domains are 9-bit masks (bit d-1 set = digit d still possible).

Usage:
    python3 killer_sudoku.py                    # easy, medium, hard with prop
    python3 killer_sudoku.py --algo all         # compare bt, fc, mrv, prop
    python3 killer_sudoku.py --file my.txt      # own puzzle (format below)
    python3 killer_sudoku.py --generate 3 --seed 9   # make a new puzzle

Puzzle file format: 9 lines of 9 letters (cage id per cell), then one line
per cage "A=15".
"""

import argparse
import itertools
import random
import time

ALL = 0x1FF
BIT = [0] + [1 << (d - 1) for d in range(1, 10)]


def popcount(m):
    return bin(m).count("1")


def digits(m):
    return [d for d in range(1, 10) if m & BIT[d]]


ROWS = [[r * 9 + c for c in range(9)] for r in range(9)]
COLS = [[r * 9 + c for r in range(9)] for c in range(9)]
BOXES = [[(br + r) * 9 + bc + c for r in range(3) for c in range(3)]
         for br in (0, 3, 6) for bc in (0, 3, 6)]
UNITS = ROWS + COLS + BOXES


# --- puzzles ------------------------------------------------------------------
# Generated with --generate (cages grown at random over a random solved grid,
# kept only if the solution is unique). Easy = small cages, hard = big cages.
PUZZLES = {
    # generated with: --generate 1 --seed 7
    "easy": """
ABCDDEEFG
HIJKKKFFG
HILMNNOPQ
RSTMUVOWX
YZTabcdWe
fghaiccWe
jjkalllmn
ojkppqrsn
otkuqqssv
A=8 B=6 C=2 D=7 E=12 F=10 G=13 H=4 I=12 J=9 K=15 L=4 M=11 N=7 O=11 P=3
Q=6 R=9 S=8 T=13 U=5 V=4 W=23 X=1 Y=2 Z=4 a=18 b=1 c=13 d=7 e=7 f=5
g=3 h=1 i=9 j=9 k=16 l=21 m=2 n=10 o=11 p=8 q=17 r=6 s=10 t=9 u=5 v=8
""",
    # generated with: --generate 2 --seed 14
    "medium": """
ABBBCCCDD
AAEEFFGGH
IIJJFFKKH
ILMMNOPQQ
RRMMNOPSS
RTTUVWXXS
YTUUVWZXa
bccddeZfa
bgcchiifj
A=14 B=19 C=14 D=3 E=9 F=18 G=17 H=11 I=15 J=8 K=8 L=9 M=23 N=9 O=9 P=12
Q=13 R=13 S=10 T=14 U=11 V=16 W=11 X=14 Y=5 Z=5 a=17 b=11 c=26 d=5 e=2 f=11
g=2 h=8 i=12 j=1
""",
    # generated with: --generate 3 --seed 21
    "hard": """
ABBCCDEEF
AABBGDEFF
AHBIGEEFJ
AHKILLLMM
NNKOOPQQQ
RRRRRPPPS
TTTUUVVWW
XXUUUYYZa
XbbbccdZZ
A=24 B=31 C=9 D=6 E=23 F=24 G=15 H=9 I=5 J=7 K=9 L=9 M=15 N=15 O=14 P=24
Q=7 R=21 S=3 T=12 U=24 V=15 W=6 X=17 Y=15 Z=10 a=5 b=14 c=9 d=8
""",
}


def parse(text):
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    grid, sums = lines[:9], {}
    if any(len(r) != 9 for r in grid):
        raise ValueError("the first 9 lines must have 9 cage letters each")
    for ln in lines[9:]:
        for tok in ln.split():
            k, v = tok.split("=")
            sums[k] = int(v)
    cages = {}
    for r in range(9):
        for c in range(9):
            cages.setdefault(grid[r][c], []).append(r * 9 + c)
    missing = set(cages) - set(sums)
    if missing:
        raise ValueError(f"no sum given for cages {sorted(missing)}")
    return [(sums[k], cells) for k, cells in cages.items()]


def to_text(cages):
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789@#$%&*+?"
    grid = [["?"] * 9 for _ in range(9)]
    out = []
    for i, (s, cells) in enumerate(cages):
        for x in cells:
            grid[x // 9][x % 9] = labels[i]
        out.append(f"{labels[i]}={s}")
    body = "\n".join("".join(r) for r in grid)
    sums = "\n".join(" ".join(out[i:i + 16]) for i in range(0, len(out), 16))
    return body + "\n" + sums


# --- the CSP ------------------------------------------------------------------
class KillerCSP:
    def __init__(self, cages):
        self.cages = cages
        cov = sorted(x for _, cells in cages for x in cells)
        if cov != list(range(81)):
            raise ValueError("cages must cover every cell exactly once")
        self.cage_of = [0] * 81
        for k, (_, cells) in enumerate(cages):
            for x in cells:
                self.cage_of[x] = k
        # peers: cells that must differ from cell i (row, column, box, cage)
        self.peers = []
        for i in range(81):
            p = set()
            for u in UNITS:
                if i in u:
                    p |= set(u)
            p |= set(cages[self.cage_of[i]][1])
            p.discard(i)
            self.peers.append(sorted(p))
        # all digit sets of the right size and sum, per cage (as masks)
        self.combos = []
        for s, cells in cages:
            ms = []
            for comb in itertools.combinations(range(1, 10), len(cells)):
                if sum(comb) == s:
                    m = 0
                    for d in comb:
                        m |= BIT[d]
                    ms.append(m)
            self.combos.append(ms)
        self.stats = {"nodes": 0, "backtracks": 0}

    def initial_domains(self, use_combos):
        dom = [ALL] * 81
        if use_combos:
            for k, (_, cells) in enumerate(self.cages):
                u = 0
                for m in self.combos[k]:
                    u |= m
                for x in cells:
                    dom[x] &= u
        return dom

    # --- consistency used by plain backtracking --------------------------------
    def consistent(self, assign, i, d):
        for p in self.peers[i]:
            if assign[p] == d:
                return False
        s, cells = self.cages[self.cage_of[i]]
        total, empty = d, 0
        for x in cells:
            if x != i:
                if assign[x]:
                    total += assign[x]
                else:
                    empty += 1
        if empty == 0:
            return total == s
        return total < s

    # --- cage reasoning ------------------------------------------------------
    def cage_bounds(self, dom, k):
        """Forward-checking style cage check: the cells still open must be
        able to reach the remaining sum (min / max of their domains)."""
        s, cells = self.cages[k]
        fixed = sum(digits(dom[x])[0] for x in cells if popcount(dom[x]) == 1)
        open_cells = [x for x in cells if popcount(dom[x]) > 1]
        rest = s - fixed
        if not open_cells:
            return rest == 0
        lo = sum(min(digits(dom[x])) for x in open_cells)
        hi = sum(max(digits(dom[x])) for x in open_cells)
        return lo <= rest <= hi

    def cage_filter(self, dom, k):
        """Keep only digits that appear in some combination of the cage that
        is still compatible with every cell's domain. Returns the cells whose
        domain changed, or None on a wipe-out."""
        cells = self.cages[k][1]
        union = 0
        for m in self.combos[k]:
            ok = True
            cover = 0
            for x in cells:
                if not dom[x] & m:
                    ok = False
                    break
                cover |= dom[x] & m
            if ok and cover == m:
                union |= m
        changed = []
        for x in cells:
            nd = dom[x] & union
            if nd != dom[x]:
                if nd == 0:
                    return None
                dom[x] = nd
                changed.append(x)
        return changed

    def propagate(self, dom, start):
        """Propagation to a fixpoint. `start` = cells whose domain changed."""
        queue = list(start)
        cages_todo = set(self.cage_of[x] for x in start) if start else set(range(len(self.cages)))
        while queue or cages_todo:
            while queue:
                x = queue.pop()
                if popcount(dom[x]) == 1:  # naked single: remove from peers
                    v = dom[x]
                    for p in self.peers[x]:
                        if dom[p] & v:
                            dom[p] &= ~v
                            if dom[p] == 0:
                                return False
                            queue.append(p)
                            cages_todo.add(self.cage_of[p])
            for u in UNITS:  # hidden singles
                for d in range(1, 10):
                    where = [x for x in u if dom[x] & BIT[d]]
                    if not where:
                        return False
                    if len(where) == 1 and dom[where[0]] != BIT[d]:
                        dom[where[0]] = BIT[d]
                        queue.append(where[0])
                        cages_todo.add(self.cage_of[where[0]])
            while cages_todo and not queue:
                k = cages_todo.pop()
                ch = self.cage_filter(dom, k)
                if ch is None:
                    return False
                for x in ch:
                    queue.append(x)
        return True

    # --- solvers --------------------------------------------------------------
    def solve_bt(self, limit):
        assign = [0] * 81
        order = list(range(81))

        def rec(pos):
            if pos == 81:
                return True
            self.stats["nodes"] += 1
            if self.stats["nodes"] > limit:
                raise TimeoutError
            i = order[pos]
            for d in range(1, 10):
                if self.consistent(assign, i, d):
                    assign[i] = d
                    if rec(pos + 1):
                        return True
                    assign[i] = 0
            self.stats["backtracks"] += 1
            return False

        return assign if rec(0) else None

    def solve_search(self, mode, limit, count_to=1):
        """fc / mrv / prop. Returns a list of up to `count_to` solutions."""
        use_prop = mode == "prop"
        dom = self.initial_domains(use_combos=use_prop)
        if use_prop and not self.propagate(dom, []):
            return []
        sols = []

        def choose(dom):
            if mode == "fc":  # static order: first unassigned cell
                return next((i for i in range(81) if not assigned[i]), None)
            best, bsize = None, 10
            for i in range(81):
                if not assigned[i]:
                    s = popcount(dom[i])
                    if s < bsize:
                        best, bsize = i, s
                        if s <= 1:
                            break
            return best

        assigned = [False] * 81

        def rec(dom):
            i = choose(dom)
            if i is None:
                sols.append([digits(m)[0] for m in dom])
                return len(sols) >= count_to
            self.stats["nodes"] += 1
            if self.stats["nodes"] > limit:
                raise TimeoutError
            for d in digits(dom[i]):
                nd = dom[:]
                nd[i] = BIT[d]
                ok = True
                if use_prop:
                    ok = self.propagate(nd, [i])
                else:  # forward checking
                    for p in self.peers[i]:
                        if nd[p] & BIT[d]:
                            nd[p] &= ~BIT[d]
                            if nd[p] == 0:
                                ok = False
                                break
                    if ok:
                        ok = self.cage_bounds(nd, self.cage_of[i])
                if ok:
                    assigned[i] = True
                    if rec(nd):
                        return True
                    assigned[i] = False
            self.stats["backtracks"] += 1
            return False

        rec(dom)
        return sols

    def solve(self, mode, limit=2_000_000):
        self.stats = {"nodes": 0, "backtracks": 0}
        try:
            if mode == "bt":
                return self.solve_bt(limit)
            sols = self.solve_search(mode, limit)
            return sols[0] if sols else None
        except TimeoutError:
            return "limit"

    def count_solutions(self, upto=2, limit=200_000):
        self.stats = {"nodes": 0, "backtracks": 0}
        try:
            return len(self.solve_search("prop", limit, count_to=upto))
        except TimeoutError:
            return -1


# --- objective, landscape, output ----------------------------------------------
def objective(cages, grid):
    """Violated constraints: missing digits in the 27 units, plus for every
    cage |sum - target| and repeated digits. 0 = solved."""
    f = sum(9 - len(set(grid[x] for x in u)) for u in UNITS)
    for s, cells in cages:
        vals = [grid[x] for x in cells]
        f += abs(sum(vals) - s) + (len(vals) - len(set(vals)))
    return f


def landscape(csp):
    combos = 1
    for k in range(len(csp.cages)):
        combos *= len(csp.combos[k])
    dom = csp.initial_domains(True)
    prod = 1
    for m in dom:
        prod *= popcount(m)
    sizes = [len(c) for _, c in csp.cages]
    print(f"  {len(csp.cages)} cages, sizes {min(sizes)}-{max(sizes)}"
          f" (average {sum(sizes) / len(sizes):.1f}), no given digits")
    print(f"  naive search space 9^81 = {9 ** 81:.2e}")
    print(f"  after cage combinations: product of domain sizes = {prod:.2e}")


def show(grid, cages=None):
    for r in range(9):
        if r and r % 3 == 0:
            print("  ------+-------+------")
        row = ""
        for c in range(9):
            if c and c % 3 == 0:
                row += "| "
            v = grid[r * 9 + c] if grid else 0
            row += (str(v) if v else ".") + " "
        print("  " + row.rstrip())


def show_cages(cages):
    text = to_text(cages).splitlines()
    for ln in text[:9]:
        print("  " + " ".join(ln))
    for ln in text[9:]:
        print("  " + ln)


# --- generator ----------------------------------------------------------------
def random_solution(rng):
    """A random solved Sudoku grid (backtracking with shuffled digits)."""
    grid = [0] * 81

    def rec(i):
        if i == 81:
            return True
        r, c = divmod(i, 9)
        used = set(grid[r * 9: r * 9 + 9]) | set(grid[c::9])
        br, bc = r // 3 * 3, c // 3 * 3
        used |= {grid[(br + a) * 9 + bc + b] for a in range(3) for b in range(3)}
        ds = [d for d in range(1, 10) if d not in used]
        rng.shuffle(ds)
        for d in ds:
            grid[i] = d
            if rec(i + 1):
                return True
        grid[i] = 0
        return False

    rec(0)
    return grid


def generate(level, rng, tries=200):
    max_size = {1: 3, 2: 4, 3: 5}[level]
    for _ in range(tries):
        sol = random_solution(rng)
        free = set(range(81))
        cages = []
        while free:
            x = min(free) if rng.random() < 0.5 else rng.choice(sorted(free))
            target = rng.randint(2 if level > 1 else 1, max_size)
            cells, used = [x], {sol[x]}
            free.discard(x)
            while len(cells) < target:
                nbrs = []
                for y in cells:
                    r, c = divmod(y, 9)
                    for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                        z = rr * 9 + cc
                        if 0 <= rr < 9 and 0 <= cc < 9 and z in free and sol[z] not in used:
                            nbrs.append(z)
                if not nbrs:
                    break
                z = rng.choice(nbrs)
                cells.append(z)
                used.add(sol[z])
                free.discard(z)
            cages.append((sum(sol[y] for y in cells), sorted(cells)))
        csp = KillerCSP(cages)
        if csp.count_solutions(2) == 1:
            cages.sort(key=lambda c: min(c[1]))  # labels A, B, ... in reading order
            return cages, sol
    raise RuntimeError("no unique puzzle found")


ALGOS = ["bt", "fc", "mrv", "prop"]
NAMES = {"bt": "backtracking", "fc": "forward checking", "mrv": "FC + MRV",
         "prop": "MRV + propagation"}


def run(name, cages, algos, limit):
    print(f"\n========== {name} ==========")
    show_cages(cages)
    csp = KillerCSP(cages)
    landscape(csp)
    solved = None
    for a in algos:
        t = time.perf_counter()
        res = csp.solve(a, limit)
        t = time.perf_counter() - t
        st = csp.stats
        status = ("node limit" if res == "limit" else
                  "no solution" if res is None else "solved")
        print(f"  {NAMES[a]:<20} {status:<11} {st['nodes']:>10,} nodes"
              f" {st['backtracks']:>10,} backtracks {t:>8.3f}s")
        if isinstance(res, list):
            solved = res
    if solved:
        show(solved)
        print(f"  objective f = {objective(cages, solved)} (0 = valid solution)")


def main():
    p = argparse.ArgumentParser(description="Killer Sudoku as a CSP")
    p.add_argument("--level", choices=list(PUZZLES) + ["all"], default="all")
    p.add_argument("--file", help="puzzle file (cage letters + sums)")
    p.add_argument("--algo", choices=ALGOS + ["all"], default="prop")
    p.add_argument("--limit", type=int, default=300_000, help="node limit per solver")
    p.add_argument("--generate", type=int, choices=[1, 2, 3],
                   help="generate a new unique puzzle of this level (1 easy .. 3 hard)")
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args()

    algos = ALGOS if args.algo == "all" else [args.algo]
    if args.generate:
        cages, _ = generate(args.generate, random.Random(args.seed))
        print(to_text(cages))
        return
    if args.file:
        with open(args.file) as fh:
            run(args.file, parse(fh.read()), algos, args.limit)
        return
    levels = [l for l in PUZZLES if PUZZLES[l]] if args.level == "all" else [args.level]
    for lvl in levels:
        run(lvl, parse(PUZZLES[lvl]), algos, args.limit)


if __name__ == "__main__":
    main()
