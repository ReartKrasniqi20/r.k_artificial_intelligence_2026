"""
Search tree construction with uninformed search (shared by the three problems).

A problem only has to say:
  * initial()          the start state
  * successors(state)  list of (action, next_state) for every legal move
  * is_goal(state)
  * key(state)         a hashable form of the state (to spot repeated states)
  * show(state)        a short text form for printing / the UI

The search builds the search tree node by node. Every node remembers its
parent, the action that created it and its depth, so the tree can be printed
and the solution path read back from the goal node to the root.

Algorithms:
  * bfs    - Breadth-First Search (FIFO queue), graph search
  * dfs    - Depth-First Search (LIFO stack), graph search, optional depth limit
  * iddfs  - Iterative Deepening DFS (depth limit 0, 1, 2, ...); no repeated
             state on the current path
"""

import time
from collections import deque

TREE_CAP = 1500  # how many nodes of the tree we keep for printing / the UI


class Node:
    __slots__ = ("state", "parent", "action", "depth", "id")

    def __init__(self, state, parent=None, action=None, id=0):
        self.state, self.parent, self.action, self.id = state, parent, action, id
        self.depth = parent.depth + 1 if parent else 0

    def path(self):
        node, out = self, []
        while node:
            out.append(node)
            node = node.parent
        return out[::-1]


class Tree:
    """Records the search tree (up to TREE_CAP nodes) and the statistics."""

    def __init__(self, problem, cap=TREE_CAP):
        self.problem, self.cap = problem, cap
        self.nodes = []        # dicts: id, parent, action, depth, state, status, order
        self.by_id = {}
        self.generated = 0
        self.expanded = 0
        self.repeated = 0
        self.max_frontier = 1
        self.base = 0          # nodes generated in earlier IDDFS iterations

    def new(self, state, parent=None, action=None, status="frontier"):
        node = Node(state, parent, action, self.generated)
        self.generated += 1
        if len(self.nodes) < self.cap and (parent is None or parent.id in self.by_id):
            rec = {"id": node.id, "parent": parent.id if parent else None, "action": action,
                   "depth": node.depth, "state": self.problem.show(state), "status": status, "order": None}
            self.nodes.append(rec)
            self.by_id[node.id] = rec
        return node

    def mark(self, node, status):
        rec = self.by_id.get(node.id)
        if rec:
            rec["status"] = status

    def expand(self, node):
        rec = self.by_id.get(node.id)
        self.expanded += 1
        if rec:
            rec["order"] = self.expanded
            if rec["status"] == "frontier":
                rec["status"] = "expanded"


class Limit(Exception):
    pass


def _check(tree, deadline, max_nodes):
    done = tree.base + tree.generated
    if done >= max_nodes or (deadline and done % 2048 == 0 and time.perf_counter() > deadline):
        raise Limit


def bfs(problem, tree, deadline=None, max_nodes=3_000_000, **_):
    root = tree.new(problem.initial())
    if problem.is_goal(root.state):
        return root
    frontier = deque([root])
    seen = {problem.key(root.state)}  # explored + frontier
    while frontier:
        node = frontier.popleft()
        tree.expand(node)
        for action, child_state in problem.successors(node.state):
            _check(tree, deadline, max_nodes)
            k = problem.key(child_state)
            if k in seen:
                tree.repeated += 1
                tree.new(child_state, node, action, "repeated")
                continue
            child = tree.new(child_state, node, action)
            if problem.is_goal(child_state):  # goal test when generated
                tree.mark(child, "goal")
                return child
            seen.add(k)
            frontier.append(child)
        tree.max_frontier = max(tree.max_frontier, len(frontier))
    return None


def dfs(problem, tree, deadline=None, max_nodes=3_000_000, depth_limit=None, **_):
    """Graph-search DFS. explored maps state -> depth it was expanded at.
    Without a depth limit a state is never expanded twice. With a limit, a
    state is expanded again if it is reached by a shorter path; otherwise a
    state first met deep down (near the limit) would block a solution that
    passes through it at a smaller depth."""
    def seen(k, depth):
        d = explored.get(k)
        return d is not None and (depth_limit is None or d <= depth)

    root = tree.new(problem.initial())
    stack = [root]
    explored = {}
    while stack:
        node = stack.pop()
        if problem.is_goal(node.state):  # goal test when expanded
            tree.mark(node, "goal")
            return node
        k = problem.key(node.state)
        if seen(k, node.depth):
            tree.repeated += 1
            tree.mark(node, "repeated")
            continue
        explored[k] = node.depth
        tree.expand(node)
        if depth_limit is not None and node.depth >= depth_limit:
            tree.mark(node, "cutoff")
            continue
        children = []
        for action, child_state in problem.successors(node.state):
            _check(tree, deadline, max_nodes)
            if seen(problem.key(child_state), node.depth + 1):
                tree.repeated += 1
                tree.new(child_state, node, action, "repeated")
                continue
            children.append(tree.new(child_state, node, action))
        stack.extend(reversed(children))  # first action is explored first
        tree.max_frontier = max(tree.max_frontier, len(stack))
    return None


def iddfs(problem, new_tree, deadline=None, max_nodes=3_000_000, max_depth=60, iterations=None):
    """Depth-limited DFS with limit 0, 1, 2, ... Each iteration builds a new
    tree (the tree of the last iteration is the one returned)."""
    total = 0
    for limit in range(max_depth + 1):
        tree = new_tree()
        tree.base = total
        cutoff = False

        def dls(node, on_path):
            nonlocal cutoff
            if problem.is_goal(node.state):
                tree.mark(node, "goal")
                return node
            if node.depth == limit:
                cutoff = True
                tree.mark(node, "cutoff")
                return None
            tree.expand(node)
            tree.max_frontier = max(tree.max_frontier, node.depth + 1)  # stack depth
            for action, child_state in problem.successors(node.state):
                _check(tree, deadline, max_nodes)
                k = problem.key(child_state)
                if k in on_path:  # never repeat a state on the current path
                    tree.repeated += 1
                    tree.new(child_state, node, action, "repeated")
                    continue
                child = tree.new(child_state, node, action)
                on_path.add(k)
                found = dls(child, on_path)
                on_path.discard(k)
                if found:
                    return found
            return None

        root = tree.new(problem.initial())
        found = dls(root, {problem.key(root.state)})
        total += tree.generated
        iterations.append({"limit": limit, "nodes": tree.generated,
                           "result": "found" if found else ("cutoff" if cutoff else "failure")})
        if found or not cutoff:
            return found
    return None


def solve(problem, algo="bfs", time_limit=None, max_nodes=3_000_000, depth_limit=None, cap=TREE_CAP):
    """Run one algorithm and return a JSON-friendly result."""
    import sys
    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))
    deadline = time.perf_counter() + time_limit if time_limit else None
    trees = [Tree(problem, cap)]
    iterations = []

    def new_tree():
        trees.append(Tree(problem, cap))
        return trees[-1]

    t0 = time.perf_counter()
    status, goal = "ok", None
    try:
        if algo == "bfs":
            goal = bfs(problem, trees[0], deadline, max_nodes)
        elif algo == "dfs":
            goal = dfs(problem, trees[0], deadline, max_nodes, depth_limit=depth_limit)
        elif algo == "iddfs":
            trees.clear()
            goal = iddfs(problem, new_tree, deadline, max_nodes,
                         max_depth=depth_limit if depth_limit is not None else 60, iterations=iterations)
        else:
            raise ValueError(f"unknown algorithm {algo}")
    except Limit:
        status = "limit"
    elapsed = time.perf_counter() - t0
    tree = trees[-1]
    path = goal.path() if goal else []
    path_ids = {n.id for n in path}
    # make sure the solution path is part of the recorded tree (first 400 steps)
    for n in path[:400]:
        if n.id not in tree.by_id:
            rec = {"id": n.id, "parent": n.parent.id if n.parent else None, "action": n.action,
                   "depth": n.depth, "state": problem.show(n.state),
                   "status": "goal" if n is goal else "expanded", "order": None}
            tree.nodes.append(rec)
            tree.by_id[n.id] = rec
    for rec in tree.nodes:
        rec["on_path"] = rec["id"] in path_ids
    return {
        "status": status,
        "solved": goal is not None,
        "time": elapsed,
        "generated": tree.base + tree.generated,
        "expanded": sum(t.expanded for t in trees),
        "repeated": sum(t.repeated for t in trees),
        "max_frontier": max(t.max_frontier for t in trees),
        "depth": goal.depth if goal else None,
        "path": [{"action": n.action, "state": problem.show(n.state)} for n in path],
        "tree": tree.nodes,
        "tree_complete": len(tree.nodes) < cap,
        "iterations": iterations,
    }


# --- printing --------------------------------------------------------------------
def print_tree(nodes, max_depth=3, max_lines=60):
    """Print the recorded tree as an indented outline."""
    children = {}
    for rec in nodes:
        children.setdefault(rec["parent"], []).append(rec)
    lines = []

    def walk(rec, prefix, last):
        if len(lines) >= max_lines:
            return
        tag = {"goal": " <- GOAL", "repeated": " (repeated)", "cutoff": " (cut off)"}.get(rec["status"], "")
        order = f"#{rec['order']} " if rec["order"] else ""
        label = f"[{rec['action']}] " if rec["action"] else ""
        branch = "" if rec["parent"] is None else ("`-- " if last else "|-- ")
        lines.append(f"{prefix}{branch}{order}{label}{rec['state']}{tag}")
        if rec["depth"] >= max_depth:
            return
        kids = children.get(rec["id"], [])
        for i, c in enumerate(kids):
            ext = "" if rec["parent"] is None else ("    " if last else "|   ")
            walk(c, prefix + ext, i == len(kids) - 1)

    for root in children.get(None, []):
        walk(root, "  ", True)
    print("\n".join(lines))
    if len(lines) >= max_lines:
        print("  ...")


def report(problem, result, name):
    print(f"\n{name}: {'solved' if result['solved'] else ('stopped (limit)' if result['status'] == 'limit' else 'no solution')}"
          f" in {result['time']:.3f}s - {result['generated']:,} nodes generated,"
          f" {result['expanded']:,} expanded, {result['repeated']:,} repeated states skipped,"
          f" max frontier {result['max_frontier']:,}")
    if result["iterations"]:
        print("  IDDFS iterations: " + ", ".join(f"L={i['limit']}:{i['nodes']:,}" for i in result["iterations"]))
