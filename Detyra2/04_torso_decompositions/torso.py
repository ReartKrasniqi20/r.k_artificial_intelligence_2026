"""
Task 4 - Torso Decompositions (ESA SpOC 3, GECCO 2024)
=====================================================

Model, evaluation and helpers shared by the metaheuristics.

A solution is x = [p_1, ..., p_n, t]: a permutation of the vertices plus a
threshold t. The vertices are eliminated left to right; eliminating a vertex
joins all of its remaining neighbours into a clique (fill-in edges). The
"degree" of a vertex is the number of neighbours it still has when it is
eliminated (= its out-degree in the filled, oriented graph).

    width(x) = max degree over the positions t, t+1, ..., n-1   (the torso)
    size(x)  = n - t

Both objectives are minimised as the pair (width, t), exactly as in the
official ESA evaluation code. If any vertex (also before t) has degree > 500
the evaluation stops and the width is 501.

The quality of a set of up to 20 solutions is the hypervolume of their
(width, t) points with reference point (n, n). The ESA leaderboard shows
score = -hypervolume, so a larger hypervolume is better.
"""

import os
import random

MAX_TW = 500
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


# --- input --------------------------------------------------------------------
def load_graph(name_or_path):
    """Read an edge list (.gr). Returns (n, adjacency list of sets)."""
    path = name_or_path
    if not os.path.exists(path):
        path = os.path.join(DATA, f"{name_or_path}.gr")
    edges = []
    with open(path) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) >= 2:
                edges.append((int(parts[0]), int(parts[1])))
    n = max(max(u, v) for u, v in edges) + 1
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    return n, adj


# --- evaluation ---------------------------------------------------------------
def elimination_degrees(adj, perm, cap=MAX_TW):
    """Play the elimination game for `perm`.

    Returns the list deg[i] = degree of perm[i] when it is eliminated, or
    None if some degree exceeds `cap` (the official code then gives width 501
    to every threshold)."""
    g = [set(s) for s in adj]
    degs = []
    for v in perm:
        nb = g[v]
        d = len(nb)
        if d > cap:
            return None
        degs.append(d)
        for u in nb:  # make the neighbourhood a clique, remove v
            gu = g[u]
            gu |= nb
            gu.discard(u)
            gu.discard(v)
        g[v] = set()
    return degs


def suffix_max(degs):
    """sm[t] = max(degs[t:]) = torso width for threshold t (sm[n] = 0)."""
    n = len(degs)
    sm = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        sm[i] = max(degs[i], sm[i + 1])
    return sm


def fitness(adj, x):
    """Official objective pair (width, t) of one decision vector."""
    perm, t = x[:-1], x[-1]
    if len(set(perm)) != len(perm) or len(perm) != len(adj):
        return (MAX_TW + 1, len(adj))
    degs = elimination_degrees(adj, perm)
    if degs is None:
        return (MAX_TW + 1, t)
    return (max(degs[t:], default=0), t)


def profile_points(degs):
    """Every Pareto-optimal (width, t) pair one permutation can offer.

    For a fixed permutation the best threshold for a width w is the smallest
    t whose suffix maximum is <= w, so the trade-off curve of one
    permutation is read off the suffix maxima in a single pass."""
    sm = suffix_max(degs)
    best = {}
    for t in range(len(degs)):
        w = sm[t]
        if w not in best:
            best[w] = t  # first (smallest) t with this width
    return sorted(best.items())  # [(width, t), ...], width increasing


# --- Pareto front and hypervolume ---------------------------------------------
def non_dominated(points):
    """Keep the points (w, t) that no other point beats in both objectives."""
    front = []
    for w, t in sorted(set(points)):
        if not front or t < front[-1][1]:
            front.append((w, t))
    return front


def hypervolume(points, n):
    """2-D hypervolume (both objectives minimised) w.r.t. reference (n, n)."""
    front = [p for p in non_dominated(points) if p[0] < n and p[1] < n]
    hv = 0
    for i, (w, t) in enumerate(front):
        next_w = front[i + 1][0] if i + 1 < len(front) else n
        hv += (next_w - w) * (n - t)
    return hv


def select_k(points, n, k=20):
    """Choose at most k points of a front that keep the largest hypervolume.

    Exact dynamic programming over the sorted front (front size is small):
    best[i][j] = largest area using j points, the last one being point i."""
    front = [p for p in non_dominated(points) if p[0] < n and p[1] < n]
    m = len(front)
    if m <= k:
        return front
    NEG = float("-inf")
    # area added by point i when the next chosen point (in width order) is nxt
    def area(i, nxt_w):
        return (nxt_w - front[i][0]) * (n - front[i][1])

    # dp over points sorted by width; we fill from the right
    best = [[NEG] * (k + 1) for _ in range(m)]
    choice = [[None] * (k + 1) for _ in range(m)]
    for i in range(m - 1, -1, -1):
        best[i][1] = area(i, n)
        for j in range(2, k + 1):
            for nx in range(i + 1, m):
                if best[nx][j - 1] == NEG:
                    continue
                val = area(i, front[nx][0]) + best[nx][j - 1]
                if val > best[i][j]:
                    best[i][j], choice[i][j] = val, nx
    i0, j0 = max(((i, j) for i in range(m) for j in range(1, k + 1)),
                 key=lambda ij: best[ij[0]][ij[1]])
    chosen, i, j = [], i0, j0
    while i is not None:
        chosen.append(front[i])
        i, j = choice[i][j], j - 1
    return chosen


# --- constructive heuristics --------------------------------------------------
def greedy_order(adj, rule="min_degree", rng=None, noise=0.0):
    """Build a permutation greedily (elimination heuristics).

    min_degree : eliminate the vertex with the fewest remaining neighbours
    min_fill   : eliminate the vertex that adds the fewest fill-in edges
    `noise` > 0 picks randomly among near-best candidates (GRASP)."""
    import heapq
    rng = rng or random.Random(0)
    n = len(adj)
    g = [set(s) for s in adj]
    alive = [True] * n

    def key(v):
        if rule == "min_fill":
            nb = list(g[v])
            missing = 0
            for i in range(len(nb)):
                gi = g[nb[i]]
                for j in range(i + 1, len(nb)):
                    if nb[j] not in gi:
                        missing += 1
            return missing * 10_000 + len(g[v])
        return len(g[v])

    def jitter():
        return rng.random() * noise if noise else rng.random() * 1e-6

    heap = [(key(v) + jitter(), v) for v in range(n)]
    heapq.heapify(heap)
    stamp = [h[0] for h in heap]
    stamp = {v: k for k, v in heap}
    order = []
    while heap:
        k, v = heapq.heappop(heap)
        if not alive[v] or stamp.get(v) != k:
            continue
        alive[v] = False
        order.append(v)
        nb = g[v]
        for u in nb:
            gu = g[u]
            gu |= nb
            gu.discard(u)
            gu.discard(v)
        touched = set(nb)
        if rule == "min_fill":  # fill counts of neighbours' neighbours change too
            for u in nb:
                touched |= g[u]
        g[v] = set()
        for u in touched:
            if alive[u]:
                nk = key(u) + jitter()
                stamp[u] = nk
                heapq.heappush(heap, (nk, u))
    return order


def random_order(n, rng):
    perm = list(range(n))
    rng.shuffle(perm)
    return perm


# --- exact torso builder (builds the permutation from the END) ----------------
def build_torso(adj, w, rng=None, noise=0.0, seed=None, rule="boundary", removed=None):
    """Grow the torso R backwards, from the last position of the permutation.

    Key fact: if R is the set of vertices already placed at the end, a vertex
    u placed just before R is eliminated after everything else, so its degree
    is exactly the number of R-vertices reachable from u through vertices that
    are not in R:

        deg(u) = |N_R(C_u)|,  C_u = component of u in G[V minus R]

    This value never changes when more vertices are put in front of u, so the
    width of the torso is known exactly while it is being built. A vertex may
    be added only while its component's boundary has at most w vertices;
    components whose boundary grows above w are closed and go to the prefix.

    Which allowed vertex is taken next (`rule`):
      "boundary" - the one that shrinks the boundary most: it frees every
                   torso vertex whose only outside neighbour it is, and adds
                   itself to the boundary if it still has outside neighbours
                   (gain = freed - grows); ties -> most neighbours in R
      "mcs"      - maximum-cardinality search: most neighbours in R
    `noise` (0..1) is the probability of taking a random one of the three
    best candidates instead of the best (GRASP restricted candidate list).

    `seed` (optional) is a torso from an earlier solution, in permutation
    order. Its vertices are offered first, from the back to the front, and
    each one is kept only if it is still allowed (used by Iterated Greedy to
    repair a partly destroyed torso).

    `removed` (optional) are simplicial vertices that go to the very front of
    the prefix. Eliminating a simplicial vertex adds no edge, so the rest of
    the game is played on G minus these vertices (see simplicial_front).

    Returns (prefix S, torso R in permutation order, torso degrees)."""
    rng = rng or random.Random(0)
    n = len(adj)
    gone = set(removed or ())
    if gone:
        adj = [a - gone if a & gone else a for a in adj]
    in_r = [False] * n
    comp_of = [0] * n
    comps = {0: (set(range(n)) - gone, set())}  # id -> (vertices, boundary in R)
    live = {0}
    next_id = [1]
    r_nbrs = [0] * n                     # neighbours already in R
    out_cnt = [len(a) for a in adj]      # neighbours NOT in R
    freed = [0] * n                      # R-vertices whose only outside neighbour is u
    order, degs = [], []

    def free_last(x):
        """x in R has exactly one outside neighbour left: credit it."""
        for y in adj[x]:
            if not in_r[y]:
                freed[y] += 1
                return

    def take(u):
        """Put u in front of the torso and split its component."""
        cid = comp_of[u]
        verts, boundary = comps.pop(cid)
        live.discard(cid)
        in_r[u] = True
        order.append(u)
        degs.append(len(boundary))
        for x in adj[u]:
            out_cnt[x] -= 1
            if in_r[x]:
                if out_cnt[x] == 1:
                    free_last(x)
            else:
                r_nbrs[x] += 1
        if out_cnt[u] == 1:
            free_last(u)
        verts.discard(u)
        seen = set()
        for s in verts:  # split what is left into components
            if s in seen:
                continue
            seen.add(s)
            stack, part, bd = [s], {s}, set()
            while stack:
                a = stack.pop()
                for b in adj[a]:
                    if in_r[b]:
                        bd.add(b)
                    elif b not in seen and b in verts:
                        seen.add(b)
                        part.add(b)
                        stack.append(b)
            nid = next_id[0]
            next_id[0] += 1
            for a in part:
                comp_of[a] = nid
            comps[nid] = (part, bd)
            if len(bd) <= w:
                live.add(nid)

    for u in reversed(seed or []):
        if not in_r[u] and comp_of[u] in live:
            take(u)
    use_boundary = rule == "boundary"
    while live:
        top = []  # the 3 best (key, vertex) pairs
        for cid in live:
            for u in comps[cid][0]:
                if use_boundary:
                    key = (freed[u] - (1 if out_cnt[u] > 0 else 0), r_nbrs[u],
                           -len(adj[u]), rng.random())
                else:
                    key = (r_nbrs[u], -len(adj[u]), rng.random())
                if len(top) < 3 or key > top[-1][0]:
                    top.append((key, u))
                    top.sort(reverse=True)
                    del top[3:]
        # GRASP: with probability `noise` take a random one of the 3 best
        pick = top[0] if not noise or rng.random() >= noise else rng.choice(top)
        take(pick[1])
    prefix = [v for v in range(n) if not in_r[v]]
    return prefix, order[::-1], degs[::-1]


def prefix_order(adj, prefix, first=()):
    """Order the prefix with min-degree (its order does not change the torso,
    but every degree must stay <= 500 for the evaluation to be valid).
    `first` = simplicial vertices already eliminated before the prefix."""
    import heapq
    gone = set(first)
    g = [set(s) - gone if s & gone else set(s) for s in adj]
    pset = set(prefix)
    done = set()
    heap = [(len(g[v]), v) for v in prefix]
    heapq.heapify(heap)
    out = []
    while heap:
        d, v = heapq.heappop(heap)
        if v in done or d != len(g[v]):
            continue
        done.add(v)
        out.append(v)
        nb = g[v]
        for u in nb:
            gu = g[u]
            gu |= nb
            gu.discard(u)
            gu.discard(v)
        g[v] = set()
        for u in nb:
            if u in pset and u not in done:
                heapq.heappush(heap, (len(g[u]), u))
    return out


def simplicial_front(adj, w, cap=MAX_TW):
    """Simplicial vertices of degree > w (their neighbourhood is a clique), found
    repeatedly as earlier ones are removed. A torso of width <= w can hardly
    use them, and eliminating them first adds no fill-in edge, so they are put
    at the front of the permutation. Example: in the hard graph 300 vertices
    of a 500-clique have no other neighbour."""
    n = len(adj)
    g = [set(a) for a in adj]
    out, done = [], [False] * n
    todo = list(range(n))
    while todo:
        nxt = set()
        for v in todo:
            if done[v]:
                continue
            nb = g[v]
            if w < len(nb) <= cap and all(nb - {u} <= g[u] for u in nb):
                done[v] = True
                out.append(v)
                for u in nb:
                    g[u].discard(v)
                    nxt.add(u)
                g[v] = set()
        todo = [v for v in nxt if not done[v]]
    return out


def torso_permutation(adj, w, rng=None, noise=0.0, rule="boundary", front=None):
    """Permutation whose last n - t vertices form a torso of width <= w.
    `front`: simplicial vertices eliminated first (see simplicial_front)."""
    prefix, torso, _ = build_torso(adj, w, rng, noise, rule=rule, removed=front)
    front = list(front or [])
    fset = set(front)
    rest = [v for v in prefix if v not in fset]
    return front + prefix_order(adj, rest, first=front) + torso, len(prefix)
