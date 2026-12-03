# Task 4 – Torso Decompositions (Metaheuristics)

## Problem
[ESA SpOC 3 – Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About) (GECCO 2024). The input is a connected undirected graph `G` with vertices `0..n−1`. The three official graphs are in `data/`, copied from [github.com/esa/SpOC3](https://github.com/esa/SpOC3) (ESA Advanced Concepts Team, GPL-3.0):

| Graph | ESA problem id | Vertices `n` | Edges `m` | Max degree |
|---|---|---|---|---|
| `easy.gr` | small-graph | 1 357 | 2 280 | 7 |
| `medium.gr` | medium-graph | 1 399 | 13 799 | 92 |
| `hard.gr` | large-graph | 2 426 | 253 895 | 538 |

A solution is a decision vector **`x = [p₁, …, pₙ, t]`**: a **permutation** of the vertices and a **threshold** `t ∈ {0..n−1}`.

**Elimination game.** Scan the permutation from left to right. When a vertex `u` is reached, connect all of its remaining (later) neighbours to each other (**fill-in edges**), then remove `u`. The **degree** of `u` is the number of neighbours it still has at that moment, which is its out-degree in the oriented, filled graph.

- **Torso** = the last `n − t` vertices of the permutation. Its **size** is `n − t`.
- **Width** = the largest degree of a vertex in the torso.

## 1. Model
| Part | Definition |
|---|---|
| **Solution representation** | permutation `p` of `V` plus integer `t` (`n + 1` integers) |
| **Objectives** (both minimised, as in the ESA code) | `f₁ = width(p, t) = max_{i ≥ t} deg_p(p_i)` and `f₂ = t` (that is, maximise the size `n − t`) |
| **Constraints** | `p` is a permutation (no repeats). Any degree > 500, even before `t`, makes the evaluation stop with width 501 |
| **Answer** | up to **20** decision vectors that approximate the **Pareto front** |
| **Score** | **hypervolume** (HV) of the 20 points `(width, t)` with reference point `(n, n)`. The ESA leaderboard shows `−HV`. The maximum possible is `n²` |

The two objectives conflict: a larger torso (small `t`) contains more of the graph and so has a larger width. The answer is therefore a set of trade-offs, not a single solution.

**Objective for the search.** With integer widths, the hypervolume can be written as
```
HV = n² − Σ_{w = 0}^{n−1} t*(w)        t*(w) = smallest t among the points with width ≤ w
```
so **every width counts**: for every `w` we want the biggest possible torso of width `≤ w`.

## 2. Evaluation function
- `torso.elimination_degrees(perm)` plays the elimination game with Python sets. It is the same procedure as ESA's PyTorch code, including the 500 cap. Times: easy 0.01 s, medium 0.5 s, hard 3 s.
- **One permutation gives a whole trade-off curve.** For fixed `p`, the width for threshold `t` is the suffix maximum `max(deg[t:])`, so all `n` points `(width(t), t)` come from one pass (`profile_points`).
- `hypervolume(points, n)` is the exact 2-D hypervolume. `select_k` uses dynamic programming to choose the 20 points of the archive with the largest hypervolume.

## 3. Landscape
- `n! · n` decision vectors: easy `1357! · 1357 ≈ 10³⁶⁶⁶`, hard `2426! · 2426 ≈ 10⁷¹⁶³`.
- Many permutations share the same evaluation (for example, the order of the vertices before `t` doesn't change the torso; see below). The landscape has huge **plateaus**: a small move of a vertex almost never changes the maximum degree, which makes plain local search on permutations hard.

## 4. Algorithms (`metaheuristics.py`)

### Key observation: build the torso from the end
If `R` is the set of vertices already placed at the **end** of the permutation and `u` is placed right before them, then everything except `R` is eliminated before `u`. The degree of `u` is therefore known **exactly** at the moment it is placed:

```
deg(u) = | N_R( C_u ) |        C_u = connected component of u in G − R
```

That is, the number of torso vertices reachable from `u` through already-eliminated vertices. Vertices placed *in front of* `u` later never change this value. Consequences:
- a torso of width `≤ w` can be **built exactly**: a vertex may join only while the boundary of its component has `≤ w` vertices,
- the torso depends only on the **set** of vertices before `t`, not on their order (the prefix is ordered by min-degree, only to keep its degrees ≤ 500).

### Which vertex joins next: two rules
- **boundary** *(new)*: take the vertex that **shrinks the boundary most**. Adding `u` frees every torso vertex whose only outside neighbour is `u`, and adds `u` itself to the boundary if it still has outside neighbours. `gain(u) = freed(u) − grows(u)`. Ties go to the vertex with most neighbours in `R`, which keeps the torso compact. The counters are updated incrementally.
- **mcs** (maximum-cardinality search): the vertex with the most neighbours in `R`.

The idea: the width of a torso is the size of its "frontier" towards the eliminated part, so the torso should grow like a shape with a **short perimeter**.

### Simplicial front (needed for the hard graph)
A vertex is **simplicial** if its neighbours are all adjacent to each other. Eliminating it adds no fill-in edge, so it can go to the very front of the permutation without changing anything for the other vertices. For a target width `w`, `simplicial_front` repeatedly collects the simplicial vertices of degree `> w`. They can't be useful in a torso of width `w`, and they cost nothing in the prefix. The builder then works on `G` minus these vertices.

The hard graph shows why this matters. It contains a **500-clique**, and 375 of its vertices have no neighbour outside it, so they are simplicial. For a target width `w` the front takes such vertices until the clique has only `w + 1` vertices left (degree `w`). For `w = 300` the front has 298 vertices (199 from the 500-clique, 99 from a second dense part), and min-degree on the rest gives the point **(width 300, t = 298)**: a torso of 2 128 vertices. Without the front, the builder never got past torsos of 650 vertices.

### Lower bound on the width of the whole graph
Every elimination ordering has width ≥ the **degeneracy** of the graph (the largest `k` such that some subgraph has minimum degree `k`), because treewidth ≥ degeneracy. Degeneracy: easy **2**, medium **38**, hard **499**. So on the hard graph no permutation can have width below 499 at `t = 0`, and min-degree's 499 is optimal there. All the gain has to come from the torsos with `t > 0`.

### The algorithms
| Algorithm | Type | Idea |
|---|---|---|
| `greedy` | constructive | Classical elimination orderings: **min-degree** (always the vertex with fewest neighbours) and **min-fill** (fewest fill-in edges; only when `m ≤ 50 000`, too slow on hard) |
| `builder` | constructive | For every target width `w` (largest first). Pass 1: (a) simplicial front + min-degree, (b) the exact builder **seeded** with (a): its tail is kept from the back while allowed, then the torso grows. Pass 2, while time is left: the exact builder with each rule |
| `grasp` | **metaheuristic** | GRASP: randomized constructions for random `w`. Half of the time it uses front + *randomized* min-degree followed by the seeded builder, otherwise the builder with a random rule. Both use a restricted candidate list: with a small probability they take one of the **3 best** candidates instead of the best |
| `ig` | **metaheuristic** (local search) | **Iterated Greedy** with simulated-annealing acceptance. *Destroy*: drop a random torso vertex and its closest torso neighbours (1–3 % of the torso). *Repair*: rebuild from what is left (`build_torso(seed=…)`). Kept vertices are re-checked from the back, so a vertex whose degree became `> w` leaves too, then the torso grows again. *Accept*: if the torso doesn't shrink, or with probability `e^{Δ/T}` (T cools from 2 to 0.1) |
| `hc` | local search | Hill Climbing on the permutation: shift one vertex up to `n/20` positions, accept if the HV of the curve doesn't drop |
| `sa` | metaheuristic | Simulated Annealing on the permutation: same moves, worse moves accepted with probability `e^{Δ/T}` |

Every evaluated permutation goes into an **archive** (best `t` per width). At the end the best 20 points are chosen, **re-checked with the official rules** (`fitness()`), and written to `results/<graph>_<algo>.json` in the ESA submission format. The pipeline (`--algo all`) is `greedy → builder → grasp → ig` on one shared archive.

## 5. Results

### Easy graph: every algorithm on its own (`--algo compare --time 30`)
| Algorithm | HV of the 20 points | Points in the archive | Time |
|---|---|---|---|
| greedy (min-degree + min-fill) | 1 814 574 | 22 | 0.1 s |
| hill climbing (permutation) | 1 813 270 | 49 | 30 s |
| simulated annealing (permutation) | 1 813 576 | 46 | 30 s |
| builder, rule *mcs* only | 1 826 062 | 24 | 2.5 s |
| **builder (front, seeded, boundary + mcs)** | **1 829 915** | 25 | 7.4 s |
| GRASP (randomized constructions) | 1 829 911 | 32 | 30 s |
| Iterated Greedy (from the builder) | 1 829 915 | 25 | 37 s |

HC and SA start from the min-degree ordering and run for the same time. GRASP alone gets within 4 of the deterministic builder. IG starts from the builder and keeps its result. A longer run (5 min of GRASP and 5 min of IG, 16 213 destroy/repair steps) found no better point either, so on the easy graph the builder's solution is a local optimum for these neighbourhoods.

### Pipeline per graph (`--algo all`), compared with the ESA leaderboard
| Graph | greedy | + builder | + GRASP | + IG = **final** | `n²` (max) | ESA #1 | Would place on the ESA leaderboard |
|---|---|---|---|---|---|---|---|
| easy (30 s/phase) | 1 814 574 | 1 829 915 | 1 829 915 | **1 829 915** | 1 841 449 | 1 829 919 | 3rd of 15 (between 1 829 917 and 1 829 891) |
| medium (150 s/phase) | 1 605 253 | 1 678 067 | 1 682 045 | 1 683 109 → **1 684 331** (+20 min IG) | 1 957 201 | 1 745 122 | 6th of 11 (between 1 725 223 and 1 661 858) |
| hard (900 s/phase, `--grid 16`) | 4 793 652 | 5 275 901 | 5 275 994 | **5 328 595** | 5 885 476 | 5 493 062 | 5th of 12 (between 5 433 672 and 5 164 088) |

For medium, the pipeline result was continued with `--init` and 20 more minutes of Iterated Greedy (3 140 steps, 34 improvements), which reached **1 684 331**. This is the submitted file.

Final hypervolumes: **1 829 915** (easy), **1 684 331** (medium) and **5 328 595** (hard). They were also re-checked with a separate line-by-line port of the official ESA evaluation code, which gave exactly the same values.

The chosen points on the easy graph (`width, t`):
`(0,1356) (1,1084) (2,1068) (3,1044) (4,1012) (5,972) (6,924) (7,868) (8,777) (9,679) (10,575) (11,466) (12,353) (13,237) (14,119) (15,0)`.
The archive has only 16 non-dominated points, so all of them are submitted.

For example, with width 10 the torso already holds 782 of the 1 357 vertices, and width 15 covers the whole graph. Min-degree needs width 20 for that.

### What this shows
- **Min-degree / min-fill** find a reasonable full ordering, but their small widths are useless: only the last few vertices have a small degree, so `t ≈ n`.
- **Hill climbing and simulated annealing on permutations** barely move. The landscape is flat (almost every shift leaves the maximum degree unchanged), and one evaluation is expensive (3 s on hard).
- **The exact builder** is what makes the difference, because it controls the width *exactly* while it builds. The **boundary rule** (short perimeter) beats maximum-cardinality search: on easy the HV goes from 1 826 062 (mcs) to **1 829 915**, the ESA winning score is 1 829 919, and the full graph gets width 15 instead of 20.
- **GRASP and Iterated Greedy** search around the builder's solutions. On easy the deterministic builder is already a local optimum. On medium they add +5 042, and on hard Iterated Greedy adds **+52 601**: its destroy-and-repair steps found torsos of 1 000–1 370 vertices for widths 189–282, where front + min-degree only had about 250.
- **Medium and hard** are much denser and one evaluation costs 0.5–3 s in pure Python. On hard, the simplicial front turned the curve for widths ≥ 300 from `t ≈ 1 800–2 400` into `t = 0…335`. Below width 300 a second dense block (a 298-clique with 368 outside neighbours) is the obstacle. Simply moving part of it to the prefix pushes prefix degrees above the 500 cap (degree 514), so only the slower destroy-and-repair search makes progress there. Handling that block directly is the next step towards the leaders.
- In short: for a metaheuristic, the **representation and the construction** matter more than the search scheme on top of it.

## How to run
```bash
python3 metaheuristics.py --graph easy --time 30                 # pipeline
python3 metaheuristics.py --graph easy --algo compare --time 30  # each algorithm alone
python3 metaheuristics.py --graph medium --time 150
python3 metaheuristics.py --graph hard --time 900 --grid 16      # slow: ~3 s per evaluation
# continue improving an earlier result, e.g. 30 more minutes of Iterated Greedy:
python3 metaheuristics.py --graph hard --algo ig --time 1800 --grid 16 --init results/hard_all.json --out results/hard_ig.json
```
Output: the HV after each phase, the chosen `(width, t)` points, and `results/<graph>_<algo>.json` in the ESA submission format:
```json
[{"decisionVector": [[p1, ..., pn, t], ...], "problem": "small-graph", "challenge": "spoc-3-torso-decompositions"}]
```
