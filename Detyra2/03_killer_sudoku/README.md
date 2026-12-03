# Task 3 – Killer Sudoku (Constraint Programming)

## Problem
[Killer Sudoku](https://sudoku.com/killer) starts from an **empty** 9×9 grid that is split into **cages**: groups of cells with a target sum. Fill in 1–9 so that
- every row, column and 3×3 box contains 1–9 exactly once (the usual Sudoku rules),
- the digits in each cage add up to the cage's sum,
- a digit appears at most once in a cage.

## 1. CSP model
| Part | Definition |
|---|---|
| **Variables** | `X_i`, one per cell, `i = 0..80` |
| **Domains** | `D_i = {1..9}`, stored as a 9-bit mask |
| **Constraints** | `AllDifferent` on the 9 rows, 9 columns and 9 boxes. For every cage `k`: `AllDifferent(cage_k)` and `Σ_{i ∈ cage_k} X_i = sum_k` |

A cage is a *global* constraint: its sum and its distinct digits together allow only a few digit sets. For example, a 2-cell cage with sum 3 can only be `{1,2}`, and a 4-cell cage with sum 30 only `{6,7,8,9}`. The program precomputes, for every cage, all digit sets of the right size and sum (`combos`).

## 2. Objective function
```
f = Σ over the 27 units (9 − #distinct digits)
  + Σ over the cages ( |Σ cage − target| + #repeated digits in the cage )
```
`f = 0` exactly for a solved puzzle. The program prints `f` for every solution.

## 3. Landscape
| Puzzle | Cages | Cage sizes | `9^81` | Product of domain sizes after the cage combinations |
|---|---|---|---|---|
| Easy | 48 | 1–3 (avg 1.7) | 1.97·10⁷⁷ | 5.8·10⁴⁵ |
| Medium | 36 | 1–4 (avg 2.2) | 1.97·10⁷⁷ | 4.2·10⁶¹ |
| Hard | 30 | 1–5 (avg 2.7) | 1.97·10⁷⁷ | 2.8·10⁶⁴ |

Bigger cages allow more digit sets, so the space stays larger and the puzzle gets harder. The three puzzles were made by the program's generator (`--generate`): cages are grown at random over a random solved grid, and a puzzle is kept only if the CSP solver proves its solution is **unique**.

## 4. Constraint-programming techniques
The same model is solved four times, adding more reasoning each time:

| Solver | What it does |
|---|---|
| `bt`: **backtracking** | Cells in fixed order. A digit is tried only if it doesn't clash with an assigned peer and the cage's partial sum stays below its target (equal once the cage is full). On failure, undo and try the next digit |
| `fc`: **forward checking** | After `X_i = d`, remove `d` from the domains of all peers (row, column, box, cage) and check that the cage can still reach its sum (min/max of the open cells). An **empty domain** means backtrack at once, before going deeper |
| `mrv`: **FC + MRV** | Dynamic ordering: always the cell with the **smallest domain** (minimum remaining values, fail-first) |
| `prop`: **MRV + constraint propagation** | Propagate to a fixpoint after each assignment: **cage combinations** (a digit survives only if it belongs to a digit set that still fits every cell of the cage, which is generalized arc consistency for the sum constraint), **naked singles** (a fixed cell removes its value from its peers) and **hidden singles** (a digit with only one place left in a unit goes there) |

### Results (`python3 killer_sudoku.py --algo all`, limit 200 000 nodes)
| Puzzle | Backtracking | Forward checking | FC + MRV | **MRV + propagation** |
|---|---|---|---|---|
| Easy | 4 414 nodes, 0.01 s | 2 494 nodes, 0.04 s | 2 057 nodes, 0.04 s | **81 nodes, 0 backtracks, 0.01 s** |
| Medium | > 200 000 | > 200 000 | > 200 000 | **81 nodes, 0 backtracks, 0.02 s** |
| Hard | > 200 000 | > 200 000 | > 200 000 | **263 nodes, 182 backtracks, 0.09 s** |

**What this shows**
- On the easy puzzle many cages have one cell (a known digit), so even plain backtracking works. Forward checking already halves the nodes, and MRV saves some more.
- On medium and hard, the cage sum is checked only when a cage is (almost) full, which is far too late. BT, FC and MRV get lost in the search tree.
- **Propagating the cage combinations** is what solves Killer Sudoku: medium needs no backtracking at all (81 nodes = one per cell), and hard needs only 182 backtracks. The work moves from *searching* to *reasoning*. Each node costs more, but there are thousands of times fewer.

## How to run
```bash
python3 killer_sudoku.py                       # easy, medium, hard with propagation
python3 killer_sudoku.py --algo all            # compare bt, fc, mrv, prop
python3 killer_sudoku.py --level hard --algo prop
python3 killer_sudoku.py --file my_puzzle.txt  # a puzzle from sudoku.com, typed in
python3 killer_sudoku.py --generate 3 --seed 5 # a new unique hard puzzle
```
**Puzzle file format:** 9 lines of 9 letters (the cage of each cell), then the sums. This makes it easy to type in a puzzle from sudoku.com/killer:
```
ABBBCCCDD
AAEEFFGGH
...
A=14 B=19 C=14 D=3 ...
```
