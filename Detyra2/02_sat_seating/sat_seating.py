"""
Task 2 - Seating the guests as a SAT problem
============================================

100 guests, 10 tables with 10 chairs each. Given:
  * pairs of guests that must NOT sit at the same table,
  * pairs of guests that MUST sit at the same table,
  * the gender of every guest; at each table |#men - #women| <= 3.

The problem is written as a propositional formula in CNF:

  x(g,t) = "guest g sits at table t"        g = 0..G-1, t = 0..T-1

  (1) every guest at some table        OR_t x(g,t)
  (2) at most one table per guest      -x(g,t) v -x(g,t')            t < t'
  (3) at most C guests per table       AtMost_C { x(g,t) : g }        (seq. counter)
  (4) forbidden pair (a,b)             -x(a,t) v -x(b,t)              every t
  (5) together pair (a,b)              (-x(a,t) v x(b,t)) & (x(a,t) v -x(b,t))
  (6) gender balance                   AtMost_K { x(g,t) : g man }
                                       AtMost_K { x(g,t) : g woman }
      with K = floor((C + D) / 2) = 6: a full table has m + w = 10 and
      |m - w| <= 3  <=>  4 <= m <= 6  <=>  m <= 6 and w <= 6.

Because G = T * C, (2) + (3) force every table to be exactly full.
AtMost_k is encoded with Sinz's sequential counter (O(n*k) clauses, no
exponential blow-up). Guest 0 is fixed to table 0 to break the symmetry of
the (identical) tables.

The formula is written in DIMACS format and solved with a small CDCL SAT
solver (unit propagation with two watched literals, 1-UIP clause learning,
VSIDS-like activities, restarts), so nothing has to be installed. Every
model is checked again against the original constraints.

Usage:
    python3 sat_seating.py                     # default instance (seed 1)
    python3 sat_seating.py --seed 7 --forbidden 300 --together 40
    python3 sat_seating.py --unsat             # an instance that has no solution
    python3 sat_seating.py --cnf seating.cnf   # also write the DIMACS file
"""

import argparse
import random
import time


# --- instance -----------------------------------------------------------------
def make_instance(guests=100, tables=10, seats=10, forbidden=250, together=30,
                  seed=1, unsat=False):
    """Random instance with a hidden ("planted") valid seating, so a solution
    is known to exist. With unsat=True four guests are tied together by
    'together' pairs while two of them are a forbidden pair."""
    rng = random.Random(seed)
    order = list(range(guests))
    rng.shuffle(order)
    plan = {g: i // seats for i, g in enumerate(order)}  # hidden seating
    gender = {}
    for t in range(tables):
        at = [g for g in order if plan[g] == t]
        men = rng.choice([4, 5, 6])  # balanced within the planted seating
        for i, g in enumerate(at):
            gender[g] = "M" if i < men else "F"
    pairs_forbidden, pairs_together = set(), set()
    while len(pairs_forbidden) < forbidden:
        a, b = rng.sample(range(guests), 2)
        if plan[a] != plan[b]:
            pairs_forbidden.add((min(a, b), max(a, b)))
    while len(pairs_together) < together:
        a, b = rng.sample(range(guests), 2)
        if plan[a] == plan[b]:
            pairs_together.add((min(a, b), max(a, b)))
    if unsat:
        a, b, c = rng.sample(range(guests), 3)
        pairs_together |= {(min(a, b), max(a, b)), (min(b, c), max(b, c))}
        pairs_forbidden.add((min(a, c), max(a, c)))
        pairs_forbidden -= {(min(a, b), max(a, b)), (min(b, c), max(b, c))}
    return {
        "guests": guests, "tables": tables, "seats": seats, "max_diff": 3,
        "gender": gender, "forbidden": sorted(pairs_forbidden),
        "together": sorted(pairs_together),
    }


# --- CNF encoding -------------------------------------------------------------
class CNF:
    def __init__(self):
        self.nvars = 0
        self.clauses = []

    def new_var(self):
        self.nvars += 1
        return self.nvars

    def add(self, *lits):
        self.clauses.append(list(lits))

    def at_most(self, lits, k):
        """Sinz sequential counter: s(i,j) = 'at least j of lits[0..i] true'."""
        n = len(lits)
        if k >= n:
            return
        if k == 0:
            for x in lits:
                self.add(-x)
            return
        s = [[self.new_var() for _ in range(k)] for _ in range(n - 1)]
        self.add(-lits[0], s[0][0])
        for j in range(1, k):
            self.add(-s[0][j])
        for i in range(1, n - 1):
            self.add(-lits[i], s[i][0])
            self.add(-s[i - 1][0], s[i][0])
            for j in range(1, k):
                self.add(-lits[i], -s[i - 1][j - 1], s[i][j])
                self.add(-s[i - 1][j], s[i][j])
            self.add(-lits[i], -s[i - 1][k - 1])
        self.add(-lits[n - 1], -s[n - 2][k - 1])

    def dimacs(self):
        lines = [f"p cnf {self.nvars} {len(self.clauses)}"]
        lines += [" ".join(map(str, c)) + " 0" for c in self.clauses]
        return "\n".join(lines) + "\n"


def encode(inst, symmetry=True):
    G, T, C = inst["guests"], inst["tables"], inst["seats"]
    cnf = CNF()
    x = [[cnf.new_var() for t in range(T)] for g in range(G)]
    counts = {}

    def section(name, before):
        counts[name] = len(cnf.clauses) - before

    b = len(cnf.clauses)
    for g in range(G):                                      # (1)
        cnf.add(*x[g])
    section("(1) every guest at a table", b)
    b = len(cnf.clauses)
    for g in range(G):                                      # (2)
        for t in range(T):
            for u in range(t + 1, T):
                cnf.add(-x[g][t], -x[g][u])
    section("(2) at most one table per guest", b)
    b = len(cnf.clauses)
    for t in range(T):                                      # (3)
        cnf.at_most([x[g][t] for g in range(G)], C)
    section("(3) at most 10 guests per table", b)
    b = len(cnf.clauses)
    for a, c in inst["forbidden"]:                          # (4)
        for t in range(T):
            cnf.add(-x[a][t], -x[c][t])
    section("(4) forbidden pairs", b)
    b = len(cnf.clauses)
    for a, c in inst["together"]:                           # (5)
        for t in range(T):
            cnf.add(-x[a][t], x[c][t])
            cnf.add(x[a][t], -x[c][t])
    section("(5) together pairs", b)
    b = len(cnf.clauses)
    k = (C + inst["max_diff"]) // 2                         # (6)
    men = [g for g in range(G) if inst["gender"][g] == "M"]
    women = [g for g in range(G) if inst["gender"][g] == "F"]
    for t in range(T):
        cnf.at_most([x[g][t] for g in men], k)
        cnf.at_most([x[g][t] for g in women], k)
    section(f"(6) gender: at most {k} men / {k} women per table", b)
    if symmetry:
        cnf.add(x[0][0])
        counts["symmetry: guest 0 at table 0"] = 1
    return cnf, x, counts


# --- CDCL SAT solver -----------------------------------------------------------
class Solver:
    """Conflict-Driven Clause Learning with two watched literals."""

    def __init__(self, nvars, clauses):
        self.n = nvars
        self.clauses = []
        self.watches = {}
        self.value = [0] * (nvars + 1)    # 1 true, -1 false, 0 unassigned
        self.level = [0] * (nvars + 1)
        self.reason = [None] * (nvars + 1)
        self.trail = []
        self.trail_lim = []
        self.qhead = 0
        self.activity = [0.0] * (nvars + 1)
        self.inc = 1.0
        self.phase = [-1] * (nvars + 1)   # saved polarity, start with false
        self.stats = {"decisions": 0, "conflicts": 0, "propagations": 0,
                      "learned": 0, "restarts": 0}
        self.ok = True
        for c in clauses:
            c = list(dict.fromkeys(c))
            if any(-l in c for l in c):
                continue  # tautology
            if not c:
                self.ok = False
            elif len(c) == 1:
                if not self.enqueue(c[0], None):
                    self.ok = False
            else:
                self.attach(c)

    def lit_value(self, lit):
        v = self.value[abs(lit)]
        return v if lit > 0 else -v

    def attach(self, c):
        idx = len(self.clauses)
        self.clauses.append(c)
        self.watches.setdefault(-c[0], []).append(idx)
        self.watches.setdefault(-c[1], []).append(idx)
        return idx

    def enqueue(self, lit, reason):
        val = self.lit_value(lit)
        if val != 0:
            return val == 1
        v = abs(lit)
        self.value[v] = 1 if lit > 0 else -1
        self.level[v] = len(self.trail_lim)
        self.reason[v] = reason
        self.trail.append(lit)
        return True

    def propagate(self):
        """Returns the index of a conflicting clause, or None."""
        while self.qhead < len(self.trail):
            lit = self.trail[self.qhead]   # lit became true -> clauses watching -lit
            self.qhead += 1
            self.stats["propagations"] += 1
            wl = self.watches.get(lit, [])
            i = j = 0
            while i < len(wl):
                ci = wl[i]
                i += 1
                c = self.clauses[ci]
                if c[0] == -lit:
                    c[0], c[1] = c[1], c[0]
                if self.lit_value(c[0]) == 1:
                    wl[j] = ci
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if self.lit_value(c[k]) != -1:
                        c[1], c[k] = c[k], c[1]
                        self.watches.setdefault(-c[1], []).append(ci)
                        break
                else:
                    wl[j] = ci
                    j += 1
                    if not self.enqueue(c[0], ci):
                        while i < len(wl):
                            wl[j] = wl[i]
                            j += 1
                            i += 1
                        del wl[j:]
                        return ci
                    continue
            del wl[j:]
        return None

    def bump(self, v):
        self.activity[v] += self.inc
        if self.activity[v] > 1e100:
            self.activity = [a * 1e-100 for a in self.activity]
            self.inc *= 1e-100

    def analyze(self, confl):
        """1-UIP conflict analysis -> (learned clause, backjump level)."""
        seen = [False] * (self.n + 1)
        learnt = [None]
        counter = 0
        lit = None
        idx = len(self.trail) - 1
        cur = len(self.trail_lim)
        clause = self.clauses[confl]
        while True:
            for q in clause:
                if lit is not None and q == lit:
                    continue
                v = abs(q)
                if not seen[v] and self.level[v] > 0:
                    seen[v] = True
                    self.bump(v)
                    if self.level[v] >= cur:
                        counter += 1
                    else:
                        learnt.append(q)
            while not seen[abs(self.trail[idx])]:
                idx -= 1
            lit = self.trail[idx]
            idx -= 1
            seen[abs(lit)] = False
            counter -= 1
            if counter == 0:
                break
            clause = self.clauses[self.reason[abs(lit)]]
        learnt[0] = -lit
        if len(learnt) == 1:
            return learnt, 0
        bi = max(range(1, len(learnt)), key=lambda k: self.level[abs(learnt[k])])
        learnt[1], learnt[bi] = learnt[bi], learnt[1]
        return learnt, self.level[abs(learnt[1])]

    def backtrack(self, lvl):
        if len(self.trail_lim) <= lvl:
            return
        stop = self.trail_lim[lvl]
        for lit in self.trail[stop:]:
            v = abs(lit)
            self.phase[v] = self.value[v]
            self.value[v] = 0
            self.reason[v] = None
        del self.trail[stop:]
        del self.trail_lim[lvl:]
        self.qhead = len(self.trail)

    def pick(self):
        best, best_a = 0, -1.0
        act, val = self.activity, self.value
        for v in range(1, self.n + 1):
            if val[v] == 0 and act[v] > best_a:
                best, best_a = v, act[v]
        return best

    @staticmethod
    def luby(i):
        k = 1
        while (1 << k) - 1 < i:
            k += 1
        while (1 << k) - 1 != i:
            i -= (1 << (k - 1)) - 1
            k = 1
            while (1 << k) - 1 < i:
                k += 1
        return 1 << (k - 1)

    def solve(self, priority=()):
        """Returns a model (list of true variables) or None if UNSAT."""
        if not self.ok:
            return None
        for v in priority:            # decide on the x(g,t) variables first
            self.activity[v] = 1.0
        if self.propagate() is not None:
            return None
        restart_no, budget = 1, 100 * self.luby(1)
        conflicts_here = 0
        while True:
            confl = self.propagate()
            if confl is not None:
                self.stats["conflicts"] += 1
                conflicts_here += 1
                if not self.trail_lim:
                    return None
                learnt, lvl = self.analyze(confl)
                self.backtrack(lvl)
                if len(learnt) == 1:
                    self.enqueue(learnt[0], None)
                else:
                    ci = self.attach(learnt)
                    self.enqueue(learnt[0], ci)
                    self.stats["learned"] += 1
                self.inc *= 1.05
            else:
                if conflicts_here >= budget:
                    self.stats["restarts"] += 1
                    restart_no += 1
                    budget = 100 * self.luby(restart_no)
                    conflicts_here = 0
                    self.backtrack(0)
                    continue
                v = self.pick()
                if v == 0:
                    return [u for u in range(1, self.n + 1) if self.value[u] == 1]
                self.stats["decisions"] += 1
                self.trail_lim.append(len(self.trail))
                self.enqueue(v if self.phase[v] == 1 else -v, None)


# --- check / objective -----------------------------------------------------------
def violations(inst, seat):
    """Objective: number of broken constraints of a seating (0 = valid)."""
    G, T, C = inst["guests"], inst["tables"], inst["seats"]
    bad = 0
    bad += sum(1 for g in range(G) if seat.get(g) is None)
    at = {t: [g for g in range(G) if seat.get(g) == t] for t in range(T)}
    bad += sum(max(0, len(at[t]) - C) for t in range(T))
    bad += sum(1 for a, b in inst["forbidden"] if seat.get(a) == seat.get(b))
    bad += sum(1 for a, b in inst["together"] if seat.get(a) != seat.get(b))
    for t in range(T):
        m = sum(1 for g in at[t] if inst["gender"][g] == "M")
        if abs(m - (len(at[t]) - m)) > inst["max_diff"]:
            bad += 1
    return bad


def main():
    p = argparse.ArgumentParser(description="Guest seating as SAT")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--forbidden", type=int, default=250)
    p.add_argument("--together", type=int, default=30)
    p.add_argument("--unsat", action="store_true", help="make an instance with no solution")
    p.add_argument("--no-symmetry", action="store_true")
    p.add_argument("--cnf", help="write the formula to this DIMACS file")
    args = p.parse_args()

    inst = make_instance(forbidden=args.forbidden, together=args.together,
                         seed=args.seed, unsat=args.unsat)
    G, T, C = inst["guests"], inst["tables"], inst["seats"]
    men = sum(1 for g in inst["gender"].values() if g == "M")
    print(f"instance: {G} guests ({men} men, {G - men} women), {T} tables x {C} seats,"
          f" {len(inst['forbidden'])} forbidden pairs, {len(inst['together'])} together pairs")

    cnf, x, counts = encode(inst, symmetry=not args.no_symmetry)
    print(f"\nCNF: {cnf.nvars:,} variables ({G * T} x(g,t) + {cnf.nvars - G * T:,}"
          f" counter variables), {len(cnf.clauses):,} clauses")
    for name, k in counts.items():
        print(f"  {name:<45} {k:>7,} clauses")
    print(f"search space: 2^{G * T} assignments of x, {T}^{G} = 1e{G * len(str(T)) - G}"
          f" ways to give every guest a table")
    if args.cnf:
        with open(args.cnf, "w") as fh:
            fh.write(cnf.dimacs())
        print(f"DIMACS written to {args.cnf}")

    t = time.perf_counter()
    solver = Solver(cnf.nvars, [list(c) for c in cnf.clauses])
    model = solver.solve(priority=[x[g][tt] for g in range(G) for tt in range(T)])
    t = time.perf_counter() - t
    s = solver.stats
    print(f"\nCDCL: {'SAT' if model else 'UNSAT'} in {t:.2f}s - {s['decisions']:,} decisions,"
          f" {s['conflicts']:,} conflicts, {s['learned']:,} learned clauses,"
          f" {s['restarts']} restarts, {s['propagations']:,} propagations")
    if model is None:
        print("no seating satisfies all the conditions")
        return
    true = set(model)
    seat = {g: tt for g in range(G) for tt in range(T) if x[g][tt] in true}
    print(f"objective (violated constraints) = {violations(inst, seat)}  (0 = valid)\n")
    for tt in range(T):
        at = sorted(g for g in range(G) if seat[g] == tt)
        m = sum(1 for g in at if inst["gender"][g] == "M")
        names = " ".join(f"M{g + 1}" + ("m" if inst["gender"][g] == "M" else "f") for g in at)
        print(f"  table {tt + 1:>2}: {m} men / {len(at) - m} women | {names}")
    print("\n  (M<i> = guest i, m = man, f = woman)")


if __name__ == "__main__":
    main()
