"""
Task 1 - Social Golfers Problem
===============================

n = g * s golfers play golf once a week, always in g groups of s players.
Find a schedule for w weeks so that no two golfers play in the same group
more than once. The assignment's question: 32 golfers in groups of 4 (g=8,
s=4) - for how many weeks can they play? (--max answers it.)

Algorithm: Depth-First Search with backtracking.
The schedule is filled one slot at a time (week by week, group by group,
position by position). A golfer is only placed in a slot if he is not already
playing that week and has not met any player already in the group. If a slot
has no legal golfer, the search goes back (backtracks) and tries the next
golfer in the previous slot.

Symmetry breaking (cuts away schedules that are just renamings of others):
  * week 1 is fixed: groups {0..s-1}, {s..2s-1}, ...
  * players inside a group are in increasing order
  * groups in a week are ordered by their first (smallest) player
  * weeks are ordered by who plays with golfer 0 (weeks can be swapped)
Value ordering: in each slot the golfer with the fewest possible partners
left this week is tried first (fail-first).

Usage:
    python3 social_golfers.py 8 4 --max      # 32 golfers: most weeks DFS finds
    python3 social_golfers.py 8 4 7          # 32 golfers, 7 weeks
    python3 social_golfers.py 3 3 4          # g s w
    python3 social_golfers.py 5 3 7          # Kirkman's schoolgirl problem
    python3 social_golfers.py 4 4 5
"""

import argparse
import math
import time


class SearchLimit(Exception):
    pass


class SocialGolfers:
    def __init__(self, g, s, w, time_limit=None):
        self.g, self.s, self.w = g, s, w
        self.n = g * s
        # schedule[week][group] = list of golfers
        self.schedule = [[[] for _ in range(g)] for _ in range(w)]
        self.met = [0] * self.n          # met[p] = bitmask of golfers p already played with
        self.full = (1 << self.n) - 1
        self.nodes = 0                   # nodes generated (golfer placements tried)
        self.backtracks = 0
        self.deadline = time.perf_counter() + time_limit if time_limit else None

    # --- constraint bookkeeping ------------------------------------------
    def add(self, week, group, p):
        members = self.schedule[week][group]
        mask = 0
        for q in members:
            mask |= 1 << q
            self.met[q] |= 1 << p
        self.met[p] |= mask
        members.append(p)

    def remove(self, week, group, p):  # the "backtrack" step
        members = self.schedule[week][group]
        members.pop()
        for q in members:
            self.met[q] &= ~(1 << p)
            self.met[p] &= ~(1 << q)

    # --- DFS with backtracking ------------------------------------------------
    def solve(self):
        # week 0 is fixed (symmetry breaking)
        for p in range(self.n):
            self.add(0, p // self.s, p)
        if self.w == 1:
            return True
        return self.dfs(1, 0, 0, 0)

    def dfs(self, week, group, pos, used):
        """Fill slot (week, group, pos). `used` = bitmask of golfers already
        placed in this week."""
        if week == self.w:
            return True  # every slot filled -> goal
        if self.deadline and self.nodes % 4096 == 0 and time.perf_counter() > self.deadline:
            raise SearchLimit
        members = self.schedule[week][group]

        if pos == 0:
            # forward check: every golfer still free this week needs at least
            # s-1 free golfers he has not met yet, or the week can't be finished
            free = self.full & ~used
            f = free
            while f:
                p = (f & -f).bit_length() - 1
                f &= f - 1
                if bin(free & ~self.met[p] & ~(1 << p)).count("1") < self.s - 1:
                    self.backtracks += 1
                    return False
            # symmetry breaking: a group starts with the smallest free golfer
            first = next(p for p in range(self.n) if not used >> p & 1)
            candidates = [first]
        else:
            group_mask = 0
            for q in members:
                group_mask |= 1 << q
            low = members[-1] + 1
            if group == 0 and pos == 1 and week >= 2:
                # weeks are interchangeable: order them by golfer 0's partner
                low = max(low, self.schedule[week - 1][0][1] + 1)
            candidates = [p for p in range(low, self.n)
                          if not used >> p & 1 and not self.met[p] & group_mask]
            # fail-first value ordering: try first the golfer with the fewest
            # free golfers he could still play with this week
            free = self.full & ~used
            candidates.sort(key=lambda p: bin(free & ~self.met[p]).count("1"))

        # next slot
        if pos + 1 < self.s:
            nxt = (week, group, pos + 1)
        elif group + 1 < self.g:
            nxt = (week, group + 1, 0)
        else:
            nxt = (week + 1, 0, 0)

        for p in candidates:
            self.nodes += 1
            self.add(week, group, p)
            new_used = 0 if nxt[0] != week else used | 1 << p
            if self.dfs(*nxt, new_used):
                return True
            self.remove(week, group, p)  # backtrack
        self.backtracks += 1
        return False


# --- objective function ------------------------------------------------------
def objective(schedule, n):
    """Number of repeated meetings: for every pair of golfers that shares a
    group k times, count k - 1. f = 0  <=>  valid schedule."""
    count = {}
    for week in schedule:
        for group in week:
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    count[(a, b)] = count.get((a, b), 0) + 1
    return sum(k - 1 for k in count.values() if k > 1)


# --- landscape -----------------------------------------------------------------
def partitions_per_week(g, s):
    """Ways to split g*s golfers into g unordered groups of s."""
    return math.factorial(g * s) // (math.factorial(s) ** g * math.factorial(g))


def upper_bound_weeks(g, s):
    """Each week a golfer meets s-1 new players, and there are only n-1 others."""
    return (g * s - 1) // (s - 1) if s > 1 else float("inf")


def landscape(g, s, w):
    n = g * s
    per_week = partitions_per_week(g, s)
    print(f"Search space (landscape) for g={g}, s={s}, w={w} ({n} golfers):")
    print(f"  ways to split golfers into groups in one week = {per_week:,}")
    print(f"  all schedules (per_week)^w                  = {per_week ** w:.3e}")
    print(f"  with week 1 fixed (per_week)^(w-1)          = {per_week ** (w - 1):.3e}")
    print(f"  upper bound on weeks (n-1)/(s-1)            = {upper_bound_weeks(g, s)}")


def max_weeks(g, s, time_per_week=20, report=None):
    """Answer "for how many weeks?": run DFS for w = 1, 2, ... until it fails
    or runs out of time. Returns (best w, its schedule, list of attempts)."""
    best, best_schedule, tries = 0, None, []
    ub = upper_bound_weeks(g, s)
    w = 1
    while w <= ub:
        solver = SocialGolfers(g, s, w, time_per_week)
        t = time.perf_counter()
        try:
            ok = solver.solve()
            status = "solved" if ok else "no solution"
        except SearchLimit:
            ok, status = False, "time limit"
        attempt = {"w": w, "status": status, "time": time.perf_counter() - t,
                   "nodes": solver.nodes, "backtracks": solver.backtracks}
        tries.append(attempt)
        if report:
            report(attempt)
        if not ok:
            break
        best, best_schedule = w, [[list(gr) for gr in week] for week in solver.schedule]
        w += 1
    return best, best_schedule, tries


def show(schedule):
    width = len(str(sum(len(gr) for gr in schedule[0]) - 1))
    for i, week in enumerate(schedule):
        groups = "  ".join("{" + " ".join(str(p).rjust(width) for p in gr) + "}" for gr in week)
        print(f"  week {i + 1:2d}: {groups}")


def main():
    p = argparse.ArgumentParser(description="Social Golfers via DFS + backtracking")
    p.add_argument("g", type=int, help="number of groups")
    p.add_argument("s", type=int, help="players per group")
    p.add_argument("w", type=int, nargs="?", help="number of weeks (leave out with --max)")
    p.add_argument("--max", action="store_true", help="find the largest w DFS can schedule")
    p.add_argument("--time-limit", type=float, default=60, help="seconds (default 60; per week with --max)")
    args = p.parse_args()
    if args.max or args.w is None:
        print(f"{args.g * args.s} golfers in {args.g} groups of {args.s}: upper bound"
              f" {upper_bound_weeks(args.g, args.s)} weeks. Trying w = 1, 2, ...")
        best, sched, _ = max_weeks(args.g, args.s, args.time_limit, report=lambda a: print(
            f"  w = {a['w']:2d}: {a['status']:11s} {a['time']:8.3f}s {a['nodes']:>12,} nodes"))
        print(f"\nMost weeks found: {best}")
        if sched:
            show(sched)
            print(f"  objective f = {objective(sched, args.g * args.s)} (0 = nobody meets twice)")
        return
    if min(args.g, args.s, args.w) < 1:
        p.error("g, s and w must be >= 1")

    landscape(args.g, args.s, args.w)
    if args.w > upper_bound_weeks(args.g, args.s):
        print("\nNo solution: more weeks than the upper bound allows.")
        return

    sg = SocialGolfers(args.g, args.s, args.w, args.time_limit)
    t = time.perf_counter()
    try:
        ok = sg.solve()
    except SearchLimit:
        print(f"\nStopped after {args.time_limit:.0f}s, {sg.nodes:,} nodes generated.")
        return
    t = time.perf_counter() - t
    print(f"\nDFS backtracking: {'solved' if ok else 'no solution'} in {t:.3f}s,"
          f" {sg.nodes:,} nodes generated, {sg.backtracks:,} backtracks")
    if ok:
        show(sg.schedule)
        print(f"  objective f = {objective(sg.schedule, sg.n)} (0 = nobody meets twice)")


if __name__ == "__main__":
    main()
