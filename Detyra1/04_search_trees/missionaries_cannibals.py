"""
Missionaries and Cannibals - search tree construction
=====================================================

N missionaries and N cannibals must cross a river with a boat that holds at
most `cap` people (and needs at least one to row). On neither bank may the
cannibals outnumber the missionaries, unless there are no missionaries there.

State: (missionaries on the left, cannibals on the left, boat side) with
boat side "L" or "R". Start (N, N, L), goal (0, 0, R).

Usage:
    python3 missionaries_cannibals.py                 # 3 and 3, boat of 2, BFS
    python3 missionaries_cannibals.py --algo all
    python3 missionaries_cannibals.py -n 4 --boat 3
"""

import argparse

from search_tree import solve, print_tree, report


class MissionariesCannibals:
    def __init__(self, n=3, boat=2):
        self.n, self.boat = n, boat
        # every load the boat can carry: (missionaries, cannibals)
        self.loads = [(m, c) for m in range(boat + 1) for c in range(boat + 1) if 1 <= m + c <= boat]

    def initial(self):
        return (self.n, self.n, "L")

    def is_goal(self, state):
        return state == (0, 0, "R")

    def key(self, state):
        return state

    def safe(self, m, c):
        n = self.n
        return 0 <= m <= n and 0 <= c <= n and (m == 0 or m >= c) and (n - m == 0 or n - m >= n - c)

    def successors(self, state):
        m, c, side = state
        sign = -1 if side == "L" else 1
        out = []
        for dm, dc in self.loads:
            nm, nc = m + sign * dm, c + sign * dc
            if self.safe(nm, nc):
                arrow = "->" if side == "L" else "<-"
                label = (f"{dm}M" if dm else "") + (f"{dc}C" if dc else "") + " " + arrow
                out.append((label, (nm, nc, "R" if side == "L" else "L")))
        return out

    def show(self, state):
        m, c, side = state
        return f"{m}M{c}C {'B|' if side == 'L' else '|B'} {self.n - m}M{self.n - c}C"


def objective(state, n):
    """People still on the left bank. f = 0 <=> everyone crossed."""
    return state[0] + state[1]


def landscape(n):
    total = (n + 1) * (n + 1) * 2
    p = MissionariesCannibals(n)
    valid = sum(1 for m in range(n + 1) for c in range(n + 1) if p.safe(m, c)) * 2
    return {"total": total, "valid": valid}


def main():
    p = argparse.ArgumentParser(description="Missionaries & cannibals search tree")
    p.add_argument("-n", type=int, default=3, help="missionaries = cannibals = n")
    p.add_argument("--boat", type=int, default=2, help="boat capacity")
    p.add_argument("--algo", choices=["bfs", "dfs", "iddfs", "all"], default="bfs")
    p.add_argument("--tree-depth", type=int, default=4, help="levels of the tree to print")
    args = p.parse_args()

    L = landscape(args.n)
    print(f"Landscape: {L['total']} states (m, c, boat), {L['valid']} of them safe")
    algos = ["bfs", "dfs", "iddfs"] if args.algo == "all" else [args.algo]
    for a in algos:
        prob = MissionariesCannibals(args.n, args.boat)
        res = solve(prob, a, 60)
        report(prob, res, a.upper())
        if res["solved"]:
            print(f"  solution: {res['depth']} crossings")
            for step in res["path"]:
                print(f"    {step['action'] or 'start':8s} {step['state']}")
        print(f"  search tree (first {args.tree_depth} levels, #k = k-th node expanded):")
        print_tree(res["tree"], args.tree_depth)


if __name__ == "__main__":
    main()
