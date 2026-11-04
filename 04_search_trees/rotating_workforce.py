"""
Rotating Workforce Scheduling - search tree construction
========================================================

n employees work a rotating schedule of n weeks: employee 1 works week 1 of
the table, then week 2, ... and wraps around. So the table (n rows x 7 days)
is really one long cyclic sequence of 7n days.

Every day gets one shift: D (day), A (afternoon), N (night) or - (day off).
Constraints:
  * demand:      each day of the week needs exactly the given number of
                 people on each shift (column sums of the table)
  * rest time:   forbidden shift changes N->D, N->A, A->D
  * work blocks: between WORK_MIN and WORK_MAX working days in a row
  * off blocks:  between OFF_MIN and OFF_MAX days off in a row
  (blocks are counted cyclically: the last week continues into the first)

Search tree: the root is the empty table; each level fills the next day
(row by row) with one shift that keeps every constraint. A full table that
also passes the wrap-around checks is a goal.

Usage:
    python3 rotating_workforce.py                       # DFS (backtracking)
    python3 rotating_workforce.py --instance five --algo all
"""

import argparse
import math

from search_tree import solve, print_tree, report

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SHIFTS = ["D", "A", "N"]
FORBIDDEN = {("N", "D"), ("N", "A"), ("A", "D")}

INSTANCES = {
    # 4 employees, one person on every shift every day
    "four": {"employees": 4, "demand": {"D": [1] * 7, "A": [1] * 7, "N": [1] * 7},
             "work": (2, 6), "off": (1, 3)},
    # 5 employees, lighter weekend
    "five": {"employees": 5, "demand": {"D": [2, 2, 2, 2, 2, 1, 1], "A": [1] * 7, "N": [1, 1, 1, 1, 1, 1, 0]},
             "work": (2, 6), "off": (1, 3)},
}


class RotatingWorkforce:
    def __init__(self, employees, demand, work=(2, 6), off=(1, 3)):
        self.n = employees
        self.demand = demand
        self.length = 7 * employees
        self.work_min, self.work_max = work
        self.off_min, self.off_max = off
        self.off_demand = [employees - sum(demand[s][d] for s in SHIFTS) for d in range(7)]

    def need(self, shift, day):
        return self.off_demand[day] if shift == "-" else self.demand[shift][day]

    def initial(self):
        return ""

    def key(self, state):
        return state  # every node is a different partial table (no repeats)

    def successors(self, state):
        i = len(state)
        if i == self.length:
            return []
        day, week = i % 7, i // 7
        out = []
        for v in SHIFTS + ["-"]:
            if self.allowed(state, v):
                out.append((f"W{week + 1} {DAYS[day]}={v}", state + v))
        return out

    def allowed(self, s, v):
        i = len(s)
        day = i % 7
        # demand: not more than needed on this day, counting this column so far
        used = sum(1 for k in range(day, i, 7) if s[k] == v)
        if used >= self.need(v, day):
            return False
        if not s:
            return True
        prev = s[-1]
        if (prev, v) in FORBIDDEN:
            return False
        work = v != "-"
        # length of the run of work / off days that ends at s[-1]
        run = 0
        for ch in reversed(s):
            if (ch != "-") != (prev != "-"):
                break
            run += 1
        if (prev != "-") == work:
            limit = self.work_max if work else self.off_max
            return run + 1 <= limit
        # the block before ends here: check its minimum (unless it began at
        # day 0, because then it continues from the end of the cycle)
        if run < i:
            low = self.work_min if prev != "-" else self.off_min
            if run < low:
                return False
        return True

    def is_goal(self, s):
        if len(s) != self.length:
            return False
        if (s[-1], s[0]) in FORBIDDEN:
            return False
        # cyclic block lengths
        runs, k = [], 0
        while k < len(s):
            j = k
            while j < len(s) and (s[j] != "-") == (s[k] != "-"):
                j += 1
            runs.append((s[k] != "-", j - k))
            k = j
        if len(runs) > 1 and runs[0][0] == runs[-1][0]:
            runs[0] = (runs[0][0], runs[0][1] + runs[-1][1])
            runs.pop()
        for work, length in runs:
            lo, hi = (self.work_min, self.work_max) if work else (self.off_min, self.off_max)
            if not lo <= length <= hi:
                return False
        return True

    def show(self, s):
        return s if s else "(empty)"


def objective(s, prob):
    """Constraint violations of a full table: demand misses + forbidden
    changes (cyclic). f = 0 <=> valid schedule."""
    f = 0
    for d in range(7):
        col = s[d::7]
        for v in SHIFTS + ["-"]:
            f += abs(col.count(v) - prob.need(v, d))
    f += sum(1 for k in range(len(s)) if (s[k - 1], s[k]) in FORBIDDEN)
    return f


def landscape(prob):
    naive = 4 ** prob.length
    per_day = [math.factorial(prob.n) // math.prod(math.factorial(prob.need(v, d)) for v in SHIFTS + ["-"])
               for d in range(7)]
    with_demand = math.prod(per_day)
    return {"naive": naive, "with_demand": with_demand}


def show_table(s, n):
    print("        " + " ".join(f"{d:>3}" for d in DAYS))
    for w in range(n):
        print(f"  week {w + 1} " + " ".join(f"{ch:>3}" for ch in s[w * 7:w * 7 + 7]))


def main():
    p = argparse.ArgumentParser(description="Rotating workforce scheduling search tree")
    p.add_argument("--instance", choices=INSTANCES, default="four")
    p.add_argument("--algo", choices=["bfs", "dfs", "iddfs", "all"], default="dfs")
    p.add_argument("--tree-depth", type=int, default=3)
    p.add_argument("--time-limit", type=float, default=30)
    args = p.parse_args()

    inst = INSTANCES[args.instance]
    prob = RotatingWorkforce(inst["employees"], inst["demand"], inst["work"], inst["off"])
    L = landscape(prob)
    print(f"Instance '{args.instance}': {prob.n} employees, {prob.length} days in the cycle")
    print(f"Landscape: any shift on any day 4^{prob.length} = {L['naive']:.3e},"
          f" respecting the daily demand = {L['with_demand']:.3e}")
    algos = ["bfs", "dfs", "iddfs"] if args.algo == "all" else [args.algo]
    for a in algos:
        res = solve(prob, a, args.time_limit, max_nodes=2_000_000)
        report(prob, res, a.upper())
        if res["solved"]:
            sched = res["path"][-1]["state"]
            show_table(sched, prob.n)
            print(f"  objective f = {objective(sched, prob)} (0 = all constraints met)")
        print(f"  search tree (first {args.tree_depth} levels):")
        print_tree(res["tree"], args.tree_depth, max_lines=30)


if __name__ == "__main__":
    main()
