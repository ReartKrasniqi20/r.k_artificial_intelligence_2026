# Task 1 – Blocked N-Queens (A*)

## Problem
Place **N queens** on an **N × N** board so that no two queens share a row, a column or a diagonal. Some squares are **blocked** and can't hold a queen ([problem page](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml), ASP Competition).

The input uses the competition format: `num(1). … num(N).` gives the size and `block(i,j).` marks a blocked square. The output is the set of `queen(i,j).` atoms. The example from the problem page is built in:

```
input : num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3).
output: queen(1,3). queen(2,1). queen(3,4). queen(4,2).
```

## 1. Model (search problem)
There are N queens and N rows, and two queens can't share a row, so every row holds **exactly one queen**. The rows are filled from top to bottom.

| Part | Definition |
|---|---|
| **State** | `(c₀, …, c_{k−1})`: the column of the queen in each of rows `0..k−1` |
| **Initial state** | `()`, the empty board |
| **Action** | Put a queen in row `k` on a **free** square: not blocked and not attacked by the queens already placed |
| **Goal test** | `k = N` (all queens placed). Every action keeps the board legal, so any full state is a solution |
| **Path cost** | 1 per queen, `g = k`. Every solution costs exactly **N** |

## 2. Representation
- **Variables:** `Q_r` = column of the queen in row `r`, `r = 1..N`
- **Domain:** `D(Q_r) = {c : (r,c) not blocked}`. During the search only the *free* columns remain (`free_cols()`)
- **Constraints:** `Q_r ≠ Q_s` (columns) and `|Q_r − Q_s| ≠ |r − s|` (diagonals) for every pair `r ≠ s`, plus `(r, Q_r) ∉ Blocked`. Rows are distinct by construction.

## 3. Objective function
```
f(board) = #attacking pairs + #queens on blocked squares + #missing queens
```
`f = 0` exactly for a solution. The program prints `f` for every solution it finds.

## 4. Landscape
| Instance | Free squares | Any N free squares `C(free, N)` | One queen per row `∏ free(r)` | `N!` (rows and columns distinct) |
|---|---|---|---|---|
| 4×4 example | 13 | 715 | 108 | 24 |
| 8×8, 10% blocked | 58 | 1.9·10⁹ | 7.0·10⁶ | 40 320 |
| 12×12, 15% blocked | 123 | 1.4·10¹⁶ | 1.2·10¹² | 4.8·10⁸ |
| 16×16, 10% blocked | 231 | 1.8·10²⁴ | 3.4·10¹⁸ | 2.1·10¹³ |
| 20×20, 10% blocked | 360 | 3.2·10³² | 1.2·10²⁵ | 2.4·10¹⁸ |

The one-queen-per-row model shrinks the space by many orders of magnitude before the search starts.

## 5. A* and the heuristics
A* expands the node with the smallest **f = g + h**, where `g` = queens placed and `h` estimates the queens still to place. Ties in `f` go to the **deeper** node. A child whose `h = ∞` is a proven dead end and never enters the frontier.

| | Heuristic | Definition | Admissible? |
|---|---|---|---|
| h0 | zero | `h = 0` (A* turns into uniform-cost / BFS) | yes (trivial) |
| **h1** | remaining queens | `h = N − k`. A relaxation: queens never attack each other | **yes**, it never overestimates because each missing queen costs 1 |
| **h2** | dead rows | `∞` if some remaining row has no free square, otherwise `N − k` | **yes**: `∞` only when no solution exists below the node (`h* = ∞`) |
| **h3** | constrainedness | `Σ over remaining rows of N / free(r)` (`∞` if a row has 0) | **no**: each term is ≥ 1, so a row with few free squares overestimates (e.g. 2 free squares count as `N/2`) |
| **h4** | matching *(proposed)* | `∞` if the remaining rows can't be matched to **distinct free columns** (maximum bipartite matching, Kuhn), otherwise `N − k` | **yes** |
| **h5** | matching + tie-break *(proposed)* | `f` from h4, and among equal `f` the deeper node first, then the smaller h3 | **yes** (h3 only orders ties) |

### Why h4 is admissible, and how it follows from h1–h3
- **h1** is the *relaxed problem* "queens don't attack". It's admissible but tells nothing about dead ends: every node gets `f = N`.
- **h2** adds the first lesson from the results: most of the work is in **branches that are already dead**. It detects the simplest kind, a row with no free square.
- **h3** shows the other lesson: **constrained rows are what matter**. But it overestimates, so it isn't admissible and A* loses its optimality guarantee.
- **h4** combines the two. It solves a weaker relaxation, *the remaining queens only need different columns*: diagonals between the new queens are ignored, while blocked squares and attacks from placed queens are kept. If even this relaxed problem has no solution (matching smaller than the number of rows left), the real problem has none either, so `h = ∞ = h*`. Otherwise `h = N − k ≤ h*`. The heuristic therefore never overestimates, and it is **consistent**: `h(n) ≤ 1 + h(n')` because the true cost drops by exactly one per queen. It **dominates** h2 and h1: `h4 ≥ h2 ≥ h1`.
- **h5** keeps h4's admissible value and uses h3 only to choose among nodes with the same `f`. This gives h3's guidance without losing admissibility.

### Results (`python3 blocked_queens.py`, limit 50 000 expanded nodes)
| Instance | h0 | h1 | h2 | h3 | h4 | **h5** |
|---|---|---|---|---|---|---|
| 4×4 example | 10 | 7 | 6 | 4 | 5 | **4** |
| 8×8, 10% | 1 308 | 90 | 40 | 133 | **32** | 42 |
| 10×10, 15% | 10 011 | 81 | 34 | 660 | 23 | **10** |
| 12×12, 15% | > 50 000 | 194 | 75 | 4 562 | **53** | 55 |
| 16×16, 10% | > 50 000 | 9 050 | 3 561 | > 50 000 | 2 209 | **126** |
| 20×20, 10% | > 50 000 | > 50 000 | 39 651 | > 50 000 | 14 391 | **103** |
| 8×8, 30% | 348 | 45 | 24 | 53 | **17** | 19 |

*(expanded nodes; "> 50 000" = stopped at the node limit)*

**What this shows**
- **h0** is plain BFS. The frontier explodes (400 000 nodes at 20×20).
- **h1**: all solutions cost N, so `f = N` for every node and the tie-break "deeper first" turns A* into depth-first search. It works for small boards but runs into dead ends late.
- **h2 and h4** prune: they expand 2–4× fewer nodes than h1, and h4 always beats h2 because the matching detects dead ends earlier (two rows that can only use the same column).
- **h3** alone is the worst informed heuristic: it isn't admissible, and on bigger boards its `f`-values make A* jump between levels (a huge frontier). Its *information* is still useful, which is what h5 shows.
- **h5** solves 16×16 and 20×20 with about 100 expanded nodes, where h1 needs 9 050 and more than 50 000. This is the proposed heuristic: **admissible (h4) + good tie-breaking (h3)**.

## How to run
```bash
python3 blocked_queens.py                              # all built-in instances, all heuristics
python3 blocked_queens.py --n 14 --blocked 0.2 --seed 7
python3 blocked_queens.py --file instance.lp           # ASP format (num/1, block/2)
python3 blocked_queens.py --heuristics h1,h4,h5 --limit 200000
```
