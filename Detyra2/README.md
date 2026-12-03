# Detyra 2 – Informed Search, CSP, SAT and Metaheuristics

Solutions for **Detyra 2** (Artificial Intelligence 2026/27, [assignment](https://github.com/adrianymeri/Artificial-Intelligence-2026/blob/main/Detyra2.md)). This builds on [Detyra 1](../README.md) (in the root of this repository), which used uninformed search (DFS, BFS, IDDFS).

Detyra 1 searched the tree *blindly*. Here every problem uses **knowledge about the problem**: a heuristic that estimates the distance to the goal (A*), constraints that remove values before they are tried (CSP), a logical formula handed to a SAT solver, and a metaheuristic that improves solutions to a problem far too big for any complete search. Each task has its own folder with the Python code and a README with the **model**, **representation**, **objective function**, **landscape** and the **algorithm** with results.

## The tasks

### 1. Blocked N-Queens – A* with heuristics
N queens on an N×N board with blocked squares, with no two queens attacking each other.
- A* over partial boards (one queen per row), `g` = queens placed.
- **Five heuristics**: remaining queens, dead rows, constrainedness (not admissible), and the **proposed admissible** heuristics *bipartite matching* (h4) and *matching + tie-breaking by constrainedness* (h5).
- **Result:** h5 solves the 20×20 board with **103** expanded nodes, while h1 needs > 50 000.

### 2. Seating the guests – SAT formula
100 guests, 10 tables × 10 chairs, forbidden pairs, together pairs, and at most ±3 difference between men and women at each table.
- Variables `x(g,t)`. Clauses for "exactly one table", forbidden and together pairs, and **AtMost-k** cardinality constraints (sequential counter) for table capacity and gender (`|m − w| ≤ 3 ⇔ m ≤ 6 ∧ w ≤ 6`).
- **Result:** 16 780 variables, 41 011 clauses. A CDCL solver written from scratch finds a valid seating in 0.8 s and proves an impossible instance **UNSAT** in 0.1 s.

### 3. Killer Sudoku – Constraint Programming
- CSP: 81 variables, domain 1..9, `AllDifferent` on rows, columns and boxes, plus `AllDifferent` and `Sum` on every cage.
- Backtracking → forward checking → MRV → **constraint propagation** (cage combinations, naked and hidden singles).
- **Result:** the hard puzzle needs **263 nodes** with propagation. Backtracking, FC and MRV alone don't finish within 200 000 nodes.

### 4. Torso Decompositions (ESA SpOC 3) – Metaheuristics
Find permutations of a graph's vertices that trade off torso **size** against torso **width**. The score is the hypervolume of 20 points.
- Key idea: build the permutation **from the end**. The width of the torso is then known **exactly** while it is built, so for every target width the builder grows the biggest torso it can, choosing the vertex that keeps the torso's frontier short. **Simplicial vertices** (all neighbours adjacent to each other) go first, because eliminating them adds no edges.
- Metaheuristics on top: **GRASP**, **Iterated Greedy** with simulated-annealing acceptance, and for comparison **Hill Climbing** and **Simulated Annealing** on permutations, all on the official ESA graphs.
- **Result:** easy graph hypervolume **1 829 915**, against **1 829 919** for the winner of the ESA competition (99.9998 %). Medium **1 684 331** (winner 1 745 122) and hard **5 328 595** (winner 5 493 062): these would place 3rd, 6th and 5th on the ESA leaderboards. Every submitted point is re-checked with the official evaluation rules.

## How every problem is described
| Part | Meaning | Example (Killer Sudoku) |
|---|---|---|
| **Model** | what a state / solution is and what a step or move does | a grid of domains; assigning a digit to a cell |
| **Representation** | variables, domains, constraints | `X_i ∈ {1..9}`, `AllDifferent`, `Sum(cage) = s` |
| **Objective function** | a number that is 0 (or optimal) exactly for a solution | missing digits + cage-sum errors |
| **Landscape** | how big the search space is | `9^81 ≈ 2·10⁷⁷`, after propagation `2.8·10⁶⁴` |
| **Algorithm** | the technique the task asks for, with results | backtracking vs FC vs MRV vs propagation |

## The techniques
| Technique | Uses | Complete | Task |
|---|---|---|---|
| **A\*** | `f = g + h`, admissible `h` | yes, and optimal if `h` is admissible | 1 |
| **SAT / CDCL** | CNF formula, unit propagation, clause learning | yes (SAT or UNSAT) | 2 |
| **CSP** | domains, forward checking, MRV, propagation | yes | 3 |
| **Metaheuristics** | GRASP, Iterated Greedy (SA acceptance), Hill Climbing, Simulated Annealing | no (best found within the time limit) | 4 |

## What the results show
- **Information beats brute force.** Admissible heuristics (A*), constraint propagation (CSP) and clause learning (SAT) cut trees of 10²⁰–10⁷⁷ nodes down to hundreds or thousands.
- **An admissible heuristic isn't enough on its own.** In N-Queens every solution costs N, so `f` is the same everywhere. What helps is detecting dead ends (`h = ∞`) and breaking ties well.
- **Reasoning before searching.** In Killer Sudoku the cage combinations solve the medium puzzle without a single backtrack.
- **For huge problems, the representation decides.** In the torso problem, plain SA and Hill Climbing over permutations barely move (at most +0.02 % over min-degree). A construction that knows the width *exactly*, and that exploits the structure of the graph (simplicial vertices, a 500-clique in the hard graph), gives the big jump. GRASP and Iterated Greedy search around it.

## Requirements
Python 3.8+. Standard library only, nothing to install.

## Web UI
```bash
cd Detyra2
python3 ui/server.py                         # opens http://localhost:8000
```
One page with a tab per task. The page runs the same Python solvers, so the numbers match the command line.
- **Blocked N-Queens:** pick a built-in instance or a random one (N, % blocked, seed) and the heuristics. Shows the board, the A* statistics for each heuristic and the landscape.
- **SAT Seating:** set the seed and the number of forbidden / together pairs (or make the lists contradictory). Shows the clauses of each part of the formula, the CDCL statistics and the 10 tables. Hover a guest to see their pairs.
- **Killer Sudoku:** easy / medium / hard, with any of backtracking, forward checking, MRV and propagation. Draws the cages and compares the nodes.
- **Torso:** easy or medium graph, any algorithm or the whole pipeline. Draws the trade-off curve, the hypervolume and the 20 chosen points.

A run stops after 30 s (60 s for SAT; the torso limit depends on the chosen time).

## Command line
```bash
cd Detyra2
python3 01_blocked_queens/blocked_queens.py
python3 02_sat_seating/sat_seating.py
python3 03_killer_sudoku/killer_sudoku.py --algo all
python3 04_torso_decompositions/metaheuristics.py --graph easy --time 30
```
