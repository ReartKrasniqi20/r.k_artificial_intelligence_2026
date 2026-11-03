# Task 3 – Latin Square (IDDFS + Backtracking)

## Problem
Given `n`, build an `n × n` grid filled with the numbers `1..n` so that each number appears **exactly once in every row and every column**.

Example, `n = 5`:
```
1 2 3 4 5
2 1 4 5 3
3 4 5 1 2
4 5 2 3 1
5 3 1 2 4
```

## 1. Model
We treat it as a **constraint satisfaction problem**: a set of cells to fill (variables), the values each cell may take (domains), and rules every filled grid must respect (constraints).

As a **search problem**:

| Part | Definition |
|---|---|
| **State** | A partially filled grid (empty cells = 0) |
| **Initial state** | The empty grid |
| **Action** | Fill the next empty cell (row by row, left to right) with a value `v` that is not already in that row or column |
| **Goal test** | All `n²` cells filled. Every action respects the rules, so a full grid is always a valid Latin square |
| **Path cost** | 1 per filled cell. Every solution lies at depth `n²` |

## 2. Representation
- **Variables:** `x(r,c)` for each cell, `r, c ∈ {0..n-1}`, giving `n²` variables.
- **Domain:** `D(x(r,c)) = {1, 2, …, n}`.
- **Constraints (hard):**
  - Row: `x(r,c) ≠ x(r,c')` for all `c ≠ c'`
  - Column: `x(r,c) ≠ x(r',c)` for all `r ≠ r'`
- **In the code:** `grid` is an `n × n` list of lists. `row_used[r]` and `col_used[c]` are sets of the numbers already used, so the rule check takes constant time.

## 3. Objective function
Count the rule violations:

```
f(grid) = Σ_rows (n − #distinct values in the row) + Σ_columns (n − #distinct values in the column)
```

`f = 0` exactly when the grid is a Latin square, so the goal is to **minimize f to 0**. The program prints `f` for the solution it finds.

## 4. Landscape (search space size)

| Representation | Size | n = 4 | n = 5 | n = 6 |
|---|---|---|---|---|
| Any value in any cell | `n^(n²)` | 4.3·10⁹ | 2.98·10¹⁷ | 1.03·10²⁸ |
| Each row is a permutation | `(n!)^n` | 3.3·10⁵ | 2.49·10¹⁰ | 1.39·10¹⁷ |
| **Actual Latin squares** | known values | 576 | 161 280 | 812 851 200 |

Only a tiny fraction of the candidate grids are solutions. That's why we check the rules after every placement (backtracking) instead of generating full grids and testing them.

**Search tree:** depth `d = n²`, branching factor at most `b = n`.

## 5. Algorithms

### IDDFS (Iterative Deepening DFS), the main algorithm
Run a **depth-limited DFS** with limit `L = 0, 1, 2, …`. Each run goes depth-first, but never deeper than `L`:
- It returns **FOUND** when the grid is full.
- It returns **CUTOFF** when it hit the limit, so a deeper search might succeed and we raise `L` and repeat.
- It returns **FAILURE** when it searched the whole tree without hitting the limit, which means no solution exists.

Inside each run we use **backtracking**: only values that respect the row and column rules become child nodes, and when a branch fails we undo the last placement and try the next value.

- Time `O(b^d)`, memory `O(b·d)`. IDDFS uses as little memory as DFS, and like BFS it finds the shallowest solution first.

### DFS with backtracking (comparison)
The same search without a depth limit.

### Results (`python3 latin_square.py 5 --algo both`)
| Algorithm | n = 4 | n = 5 |
|---|---|---|
| IDDFS | 24 844 nodes, 0.015 s | 13 505 897 nodes, ~9 s |
| DFS backtracking | 64 nodes | 37 nodes, instant |

**Why IDDFS is so much slower here:** IDDFS is good when the solution is shallow and the depth is unknown. In a Latin square **every** solution is at the maximum depth `n²`. So every iteration with `L < n²` must explore **all** valid partial grids of depth `L` before failing, and all of that work is thrown away. Run with `-v` to see the node count of each iteration. For `n ≥ 6` IDDFS won't finish in any reasonable time, while plain backtracking still solves `n = 10` in milliseconds. This shows a weakness of ID: it suits problems with shallow goals, not problems where every goal is at a fixed maximum depth.

## How to run
```bash
python3 latin_square.py 5                    # IDDFS
python3 latin_square.py 5 -v                 # IDDFS, show each iteration
python3 latin_square.py 10 --algo backtracking
python3 latin_square.py 4 --algo both        # compare
```
