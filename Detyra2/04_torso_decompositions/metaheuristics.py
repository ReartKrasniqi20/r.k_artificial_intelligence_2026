"""
Task 4 - Torso Decompositions with metaheuristics
=================================================

Algorithms (all aim at the hypervolume of the (width, t) trade-off curve):

  * greedy  - min-degree and min-fill elimination orderings (baselines)
  * builder - for a grid of target widths w: simplicial front + min-degree,
              and the exact torso builder that grows the torso from the END of
              the permutation (torso.build_torso), seeded or with two rules
  * grasp   - Greedy Randomized Adaptive Search: the builder with random
              noise in its choices, repeated for random target widths
  * ig      - Iterated Greedy: destroy part of a torso, repair it with the
              builder, accept with the simulated-annealing rule
  * hc      - Hill Climbing on the permutation (shift moves)
  * sa      - Simulated Annealing on the permutation (shift moves)

Neighbourhood of HC / SA: "shift" move - take one vertex of the permutation and
insert it at another position not far away (|i - j| <= window). Every
candidate is evaluated exactly with the elimination game (same rules as the
ESA code). Their objective is the hypervolume of the whole trade-off curve of
one permutation.

Every evaluated permutation feeds an archive of non-dominated (width, t)
points. At the end the best 20 points (exact DP on the hypervolume) are
re-checked with the official rules and written as an ESA submission file.

`--algo all` runs the pipeline greedy -> builder -> grasp -> ig on one shared
archive (each later phase starts from what the earlier ones found);
`--algo compare` runs every algorithm alone for the same time.

Usage:
    python3 metaheuristics.py --graph easy --time 30
    python3 metaheuristics.py --graph easy --algo compare --time 30
    python3 metaheuristics.py --graph hard --time 900 --grid 16
    python3 metaheuristics.py --graph hard --algo ig --time 1800 --grid 16 \
                              --init results/hard_all.json --out results/hard_ig.json
"""

import argparse
import json
import math
import os
import random
import time

import torso as T


class Archive:
    """Best known threshold for every width, with the permutation behind it."""

    def __init__(self, n):
        self.n = n
        self.best = {}  # width -> (t, perm)

    def add(self, perm, degs):
        new = False
        for w, t in T.profile_points(degs):
            if w not in self.best or t < self.best[w][0]:
                self.best[w] = (t, perm)
                new = True
        return new

    def points(self):
        return [(w, t) for w, (t, _) in self.best.items()]

    def hv20(self):
        return T.hypervolume(T.select_k(self.points(), self.n), self.n)

    def decision_vectors(self):
        chosen = T.select_k(self.points(), self.n)
        return [list(self.best[w][1]) + [t] for w, t in sorted(chosen)]


def evaluate(adj, perm, archive=None):
    degs = T.elimination_degrees(adj, perm)
    if degs is None:
        return 0, None
    if archive is not None:
        archive.add(perm, degs)
    return T.hypervolume(T.profile_points(degs), len(adj)), degs


def shift(perm, rng, window):
    n = len(perm)
    i = rng.randrange(n)
    j = min(n - 1, max(0, i + rng.randint(-window, window)))
    if i == j:
        j = (i + 1) % n
    p = perm[:]
    v = p.pop(i)
    p.insert(j, v)
    return p


# --- algorithms ---------------------------------------------------------------
def run_greedy(adj, archive, seconds, rng, log):
    """Classical elimination heuristics: min-degree, and min-fill when the
    graph is sparse enough (min-fill is slow on dense graphs)."""
    perm = T.greedy_order(adj, "min_degree", rng)
    hv, degs = evaluate(adj, perm, archive)
    log(f"min-degree: width {max(degs) if degs else '>500'}, HV(curve) {hv:,}")
    best = (hv, perm)
    if sum(len(a) for a in adj) // 2 <= 50_000:
        perm2 = T.greedy_order(adj, "min_fill", rng)
        hv2, degs2 = evaluate(adj, perm2, archive)
        log(f"min-fill:   width {max(degs2) if degs2 else '>500'}, HV(curve) {hv2:,}")
        best = max(best, (hv2, perm2))
    return best[1], best[0]


def run_hc(adj, archive, seconds, rng, log, start=None):
    end = time.time() + seconds
    cur = start or start_perm(adj, archive, rng)
    cur_hv, _ = evaluate(adj, cur, archive)
    window = max(2, len(adj) // 20)
    it = acc = 0
    while time.time() < end:
        cand = shift(cur, rng, window)
        hv, _ = evaluate(adj, cand, archive)
        it += 1
        if hv >= cur_hv:  # accept sideways moves too (plateaus are large)
            if hv > cur_hv:
                acc += 1
                log(f"  HC it {it}: HV(curve) {hv:,}")
            cur, cur_hv = cand, hv
    log(f"Hill Climbing: {it} moves evaluated, {acc} improvements")
    return cur, cur_hv


def run_sa(adj, archive, seconds, rng, log, start=None, t0=None, t_end=1.0):
    """Simulated Annealing with a geometric cooling schedule over time."""
    begin = time.time()
    end = begin + seconds
    cur = start or start_perm(adj, archive, rng)
    cur_hv, _ = evaluate(adj, cur, archive)
    best, best_hv = cur, cur_hv
    n = len(adj)
    t0 = t0 or n * 2.0  # one unit of width costs about n of hypervolume
    window = max(2, n // 20)
    it = acc = 0
    while True:
        now = time.time()
        if now >= end:
            break
        frac = (now - begin) / seconds
        temp = t0 * (t_end / t0) ** frac
        cand = shift(cur, rng, window)
        hv, _ = evaluate(adj, cand, archive)
        it += 1
        delta = hv - cur_hv
        if delta >= 0 or rng.random() < math.exp(delta / temp):
            cur, cur_hv = cand, hv
            acc += 1
            if hv > best_hv:
                best, best_hv = cand, hv
                log(f"  SA it {it} T={temp:,.0f}: HV(curve) {hv:,}")
    log(f"Simulated Annealing: {it} moves evaluated, {acc} accepted")
    return best, best_hv


GRID = 40  # number of target widths (changed with --grid)
_FRONTS = {}


def front_for(adj, w):
    """Simplicial front for width w (cached: it only depends on the graph)."""
    key = (id(adj), w)
    if key not in _FRONTS:
        _FRONTS[key] = T.simplicial_front(adj, w)
    return _FRONTS[key]


def width_grid(adj, archive, count=None):
    """Target widths: every width up to the best full-ordering width W0
    (or `count` evenly spread ones when W0 is large), largest first: the
    large widths give the biggest torsos and most of the hypervolume."""
    count = count or GRID
    w0 = min((w for w, (t, _) in archive.best.items() if t == 0), default=None)
    if w0 is None:
        w0 = min(len(adj) - 1, T.MAX_TW)
    step = max(1, w0 // count)
    return list(range(w0, 0, -step))


def front_md(adj, w, rng=None, noise=0.0):
    """Simplicial front for w, then min-degree on the rest of the graph
    (with `noise` > 0 the min-degree choices are randomized)."""
    front = front_for(adj, w)
    fset = set(front)
    if not noise:
        rest = [v for v in range(len(adj)) if v not in fset]
        return front, front + T.prefix_order(adj, rest, first=front)
    reduced = [a - fset if a & fset else a for a in adj]
    order = T.greedy_order(reduced, "min_degree", rng, noise=noise)
    return front, front + [v for v in order if v not in fset]


def seeded_build(adj, w, front, base, rng, noise=0.0):
    """Exact builder seeded with the tail of `base` (a full permutation that
    starts with `front`): its vertices are kept from the back while allowed,
    then the torso grows with the boundary rule."""
    fset = set(front)
    prefix, torso, _ = T.build_torso(adj, w, rng, noise, seed=base[len(front):],
                                     removed=front)
    perm = front + T.prefix_order(adj, [v for v in prefix if v not in fset],
                                  first=front) + torso
    return perm, len(prefix)


def run_builder(adj, archive, seconds, rng, log, noise=0.0):
    """Constructions for every target width w of the grid (largest first).
      pass 1: simplicial front + min-degree, and the exact builder seeded
              with it (fast, and the only good start on the hard graph)
      pass 2: the exact builder with the "boundary" and "mcs" rules (best on
              the easy graph), while time is left
    The archive keeps the best point for every width."""
    if not archive.best:
        run_greedy(adj, archive, seconds, rng, lambda s: None)
    n = len(adj)
    end = time.time() + seconds
    done = 0

    def report(w, label, perm, t=None):
        _, degs = evaluate(adj, perm, archive)
        if degs is None:
            log(f"  w = {w:>3} ({label}): prefix degree > {T.MAX_TW}, skipped")
            return
        if t is None:  # read the best t for this width off the curve
            sm = T.suffix_max(degs)
            t = next(i for i in range(n + 1) if sm[i] <= w)
        log(f"  w = {w:>3} ({label:<14}): torso of {n - t} vertices (t = {t}),"
            f" exact width {max(degs[t:], default=0)}")

    grid = width_grid(adj, archive)
    for w in grid:
        if time.time() > end and done:
            log(f"  time limit: pass 1 stopped at w = {w}")
            break
        front, md = front_md(adj, w)
        report(w, f"front {len(front)}+md", md)
        perm, t = seeded_build(adj, w, front, md, random.Random(w))
        report(w, "seeded", perm, t)
        done += 2
    for w in grid:
        for rule in ("boundary", "mcs"):
            if time.time() > end:
                log(f"torso builder: {done} constructions (time limit in pass 2)")
                return None, archive.hv20()
            perm, t = T.torso_permutation(adj, w, random.Random(w), noise, rule=rule,
                                          front=front_for(adj, w))
            report(w, rule, perm, t)
            done += 1
    log(f"torso builder: {done} constructions")
    return None, archive.hv20()


def run_grasp(adj, archive, seconds, rng, log, noise=0.15):
    """GRASP: randomized constructions for random target widths. Half of the
    time: front + randomized min-degree, then the seeded builder (restricted
    candidate list); otherwise the builder with a random rule and the
    restricted candidate list."""
    if not archive.best:
        run_greedy(adj, archive, seconds, rng, lambda s: None)
    end = time.time() + seconds
    grid = width_grid(adj, archive)
    it = 0
    while time.time() < end or it == 0:
        w = rng.choice(grid)
        before = archive.best.get(w, (len(adj), None))[0]
        if rng.random() < 0.5:
            front, md = front_md(adj, w, rng, noise=rng.uniform(0.5, 3.0))
            evaluate(adj, md, archive)
            perm, _ = seeded_build(adj, w, front, md, rng, rng.uniform(0.3, 1.0) * noise)
        else:
            rule = rng.choice(("boundary", "mcs"))
            perm, _ = T.torso_permutation(adj, w, rng, rng.uniform(0.3, 1.0) * noise,
                                          rule=rule, front=front_for(adj, w))
        evaluate(adj, perm, archive)
        it += 1
        if archive.best.get(w, (len(adj),))[0] < before:
            log(f"  GRASP it {it}: w = {w} now needs t = {archive.best[w][0]}"
                f" (was {before}), HV20 {archive.hv20():,}")
    log(f"GRASP: {it} randomized constructions")
    return None, archive.hv20()


def destroy_local(adj, torso, d, rng):
    """Remove a random torso vertex and its d - 1 closest torso vertices
    (BFS inside the torso), so the repair can rebuild one region."""
    tset = set(torso)
    start = rng.choice(torso)
    drop, queue = {start}, [start]
    while queue and len(drop) < d:
        v = queue.pop(0)
        nbrs = [u for u in adj[v] if u in tset and u not in drop]
        rng.shuffle(nbrs)
        for u in nbrs:
            if len(drop) >= d:
                break
            drop.add(u)
            queue.append(u)
    return drop


def run_ig(adj, archive, seconds, rng, log, t_start=2.0, t_end=0.1):
    """Iterated Greedy (destroy & repair) with simulated-annealing acceptance.

    One solution per target width w: the torso of the best permutation for w.
      destroy : move d torso vertices to the prefix: a random vertex and its
                closest torso neighbours (d = 1..3% of the torso)
      repair  : rebuild with build_torso(seed = what is left of the torso):
                kept vertices are re-checked from the back (a vertex whose
                degree became > w drops out too), then the builder grows the
                torso again (random rule, a little noise)
      accept  : if the torso is not smaller, or with probability
                exp(delta / T) if it is (T cools from 2 to 0.1)
    Every improvement is evaluated exactly and added to the archive."""
    if not archive.best:
        run_builder(adj, archive, seconds, rng, lambda s: None)
    n = len(adj)
    grid = [w for w in width_grid(adj, archive) if 0 < w and w in archive.best
            and archive.best[w][0] > 0]
    if not grid:
        log("Iterated Greedy: nothing to improve")
        return None, archive.hv20()
    cur = {w: list(archive.best[w][1][archive.best[w][0]:]) for w in grid}
    best_len = {w: len(cur[w]) for w in grid}
    begin = time.time()
    end = begin + seconds
    it = acc = imp = 0
    while time.time() < end:
        w = grid[it % len(grid)]
        it += 1
        temp = t_start * (t_end / t_start) ** ((time.time() - begin) / seconds)
        torso = cur[w]
        d = rng.randint(1, max(1, len(torso) // 33))
        drop = destroy_local(adj, torso, d, rng)
        seed = [v for v in torso if v not in drop]
        rule = rng.choice(("boundary", "mcs"))
        front = front_for(adj, w)
        fset = set(front)
        prefix, new, _ = T.build_torso(adj, w, rng, noise=0.05, seed=[v for v in seed if v not in fset],
                                       rule=rule, removed=front)
        delta = len(new) - len(torso)
        if delta >= 0 or rng.random() < math.exp(delta / temp):
            cur[w] = new
            acc += 1
        if len(new) > best_len[w]:
            perm = front + T.prefix_order(adj, [v for v in prefix if v not in fset],
                                          first=front) + new
            degs = T.elimination_degrees(adj, perm)
            if degs is not None and max(degs[n - len(new):], default=0) <= w:
                archive.add(perm, degs)
                best_len[w] = len(new)
                imp += 1
                log(f"  IG it {it}: w = {w} torso {len(new)} (t = {n - len(new)}),"
                    f" HV20 {archive.hv20():,}")
    log(f"Iterated Greedy: {it} destroy/repair steps, {acc} accepted, {imp} improvements")
    return None, archive.hv20()


def start_perm(adj, archive, rng):
    """Best full ordering found so far (t = 0), else min-degree."""
    full = [(w, p) for w, (t, p) in archive.best.items() if t == 0]
    if full:
        return list(min(full)[1])
    return T.greedy_order(adj, "min_degree", rng)


ALGOS = {"greedy": run_greedy, "builder": run_builder, "grasp": run_grasp,
         "ig": run_ig, "hc": run_hc, "sa": run_sa}


def write_submission(path, problem, xs):
    with open(path, "w") as fh:
        json.dump([{"decisionVector": xs, "problem": problem,
                    "challenge": "spoc-3-torso-decompositions"}], fh)


PROBLEM_ID = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}


def main():
    p = argparse.ArgumentParser(description="Torso decompositions via metaheuristics")
    p.add_argument("--graph", default="easy", help="easy | medium | hard | path to .gr")
    p.add_argument("--algo", choices=list(ALGOS) + ["all", "compare"], default="all")
    p.add_argument("--time", type=float, default=60, help="seconds per algorithm")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--grid", type=int, default=40, help="number of target widths")
    p.add_argument("--out", help="submission JSON (default: results/<graph>_<algo>.json)")
    p.add_argument("--init", help="start from the decision vectors of an earlier submission JSON")
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args()

    global GRID
    GRID = args.grid
    n, adj = T.load_graph(args.graph)
    m = sum(len(s) for s in adj) // 2
    print(f"graph {args.graph}: n = {n}, m = {m}, max degree {max(map(len, adj))}")
    print(f"reference point ({n}, {n}), largest possible HV = n^2 = {n * n:,}")
    log = (lambda s: None) if args.quiet else print

    pipeline = args.algo == "all"
    if pipeline:
        algos = ["greedy", "builder", "grasp", "ig"]
    elif args.algo == "compare":
        algos = list(ALGOS)
    else:
        algos = [args.algo]
    combined = Archive(n)
    shared = Archive(n)
    if args.init:
        with open(args.init) as fh:
            for x in json.load(fh)[0]["decisionVector"]:
                evaluate(adj, list(x[:-1]), shared)
        print(f"started from {args.init}: HV of 20 points {shared.hv20():,}")
        combined.best.update(shared.best)
    rows = []
    for name in algos:
        rng = random.Random(args.seed)
        archive = shared if (pipeline or args.init) else Archive(n)
        print(f"\n--- {name} ---")
        t = time.time()
        ALGOS[name](adj, archive, args.time, rng, log)
        t = time.time() - t
        hv = archive.hv20()
        for w, (tt, perm) in archive.best.items():
            if w not in combined.best or tt < combined.best[w][0]:
                combined.best[w] = (tt, perm)
        rows.append((name, hv, len(archive.best), t))
        print(f"{name}: best 20 points HV = {hv:,}  (ESA score {-hv:,}) in {t:.1f}s")

    xs = combined.decision_vectors()
    # verify every chosen vector with the official rules
    pts = [T.fitness(adj, x) for x in xs]
    hv = T.hypervolume(pts, n)
    print("\n=== summary ===")
    if pipeline:
        print("(pipeline: each row is the HV after that phase)")
    print(f"{'algorithm':<10} {'HV of 20 points':>16} {'front size':>11} {'time':>7}")
    for name, h, size, t in rows:
        print(f"{name:<10} {h:>16,} {size:>11} {t:>6.1f}s")
    print(f"combined   {hv:>16,}   -> ESA score {-hv:,}")
    print("chosen (width, t) points:", sorted(pts))

    out = args.out
    if out is None and args.graph in PROBLEM_ID:
        os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"),
                    exist_ok=True)
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results",
                           f"{args.graph}_{args.algo}.json")
    if out:
        write_submission(out, PROBLEM_ID.get(args.graph, args.graph), xs)
        print(f"submission written to {out}")


if __name__ == "__main__":
    main()
