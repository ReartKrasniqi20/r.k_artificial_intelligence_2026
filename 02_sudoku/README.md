# Task 2 – Sudoku Solver (BFS + Backtracking)

## Problem
Fill a 9×9 grid so that each **row**, **column** and **3×3 box** contains every digit 1–9 exactly once. Some cells are given at the start (the *givens*). The program includes three built-in puzzles, **Easy**, **Medium** and **Hard**, and also accepts your own.

## 1. Model
We treat Sudoku as a **constraint satisfaction problem** and solve it as a **search problem**:

| Part | Definition |
|---|---|
| **State** | A partially filled grid (81 cells, empty = 0) |
| **Initial state** | The puzzle with only the givens |
| **Action** | Choose an empty cell and write a digit that doesn't clash with its row, column or box |
| **Goal test** | No empty cells left. All actions respect the rules, so a full grid is solved |
| **Path cost** | 1 per filled cell. Every solution lies at depth = number of empty cells |

## 2. Representation
- **Variables:** one per **empty** cell, `x(r,c)`, with `r, c ∈ {0..8}`. The givens are fixed.
- **Domain:** `D(x(r,c)) = {1..9}`, reduced to the digits not already used in that cell's row, column or box (`candidates()` in the code).
- **Constraints (hard):** `AllDifferent` on each of the 27 units: 9 rows, 9 columns and 9 boxes.
- **In the code:** a grid is a tuple of 81 integers, read row by row: cell `i` is at row `i // 9`, column `i % 9`. A tuple can't be changed, so each BFS node safely keeps its own copy.

## 3. Objective function
Count how many digits are missing from the units:

```
f(grid) = Σ over the 27 units (9 − #distinct digits in the unit)
```

`f = 0` exactly when every row, column and box contains 1–9, so the goal is to **minimize f to 0**. The program prints `f` for the solution it finds.

## 4. Landscape (search space size)

| Puzzle | Givens | Empty | Naive `9^empty` | After removing digits that clash with givens |
|---|---|---|---|---|
| Easy | 30 | 51 | 4.6·10⁴⁸ | 4.3·10²² |
| Medium | 28 | 53 | 3.8·10⁵⁰ | 4.3·10²⁸ |
| Hard | 21 | 60 | 1.8·10⁵⁷ | 9.6·10³⁶ |

For comparison, an empty board has `9⁸¹ ≈ 1.97·10⁷⁷` fillings, but only about **6.67·10²¹** of them are valid Sudoku grids. The program calculates these numbers for any puzzle.

## 5. Algorithms

### BFS (Breadth-First Search), the main algorithm
- Use a **FIFO queue**, starting with the initial grid.
- Take a grid from the front. If it's full, we've found the solution.
- Otherwise choose an empty cell and add one **child grid per legal digit** to the back of the queue.
- **Backtracking / pruning:** digits that break a rule never become children. A grid whose chosen cell has *no* legal digit is a dead end: it produces no children and drops out of the queue. That abandons the branch, just like backtracking does.
- **Which cell to expand:** always the empty cell with the **fewest legal digits**. Cells with only one option are filled without branching, so the BFS queue stays small. Without this rule, plain BFS on Sudoku runs out of memory, because it stores every node of a level at once (memory `O(b^d)`).

### DFS with backtracking (comparison)
The same tree explored depth-first: fill a cell, go deeper, and on a dead end undo the last digit and try the next one.

### Results (`python3 sudoku.py --algo both`)
| Puzzle | BFS nodes expanded | Max queue size | BFS time | DFS-backtracking nodes | DFS time |
|---|---|---|---|---|---|
| Easy | 52 | 1 | 0.003 s | 52 | 0.003 s |
| Medium | 206 | 9 | 0.014 s | 131 | 0.008 s |
| Hard | 24 881 | 1 003 | ~2.1 s | 13 811 | ~1.2 s |

**What this shows:**
- **Easy:** every step has exactly one possible digit, so there's no branching. BFS and DFS do the same work.
- **Medium and Hard:** guessing is needed. BFS explores all guesses at one level before going deeper, so it keeps more nodes in memory (up to 1 003) and expands more of them. DFS commits to one guess and only backtracks if it fails, so it uses memory `O(d)`.
- All solutions are at the same depth (the number of empty cells), so BFS's main advantage, finding the *shallowest* solution, doesn't help here. DFS with backtracking is the more natural fit for Sudoku.

## How to run
```bash
python3 sudoku.py                       # easy, medium, hard with BFS
python3 sudoku.py --level hard --algo both
python3 sudoku.py --puzzle "53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79"
```
