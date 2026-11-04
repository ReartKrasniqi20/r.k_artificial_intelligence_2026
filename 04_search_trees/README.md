# Task 4 – Search Trees (8-Puzzle, Missionaries & Cannibals, Rotating Workforce Scheduling)

For each problem we define the model and build its **search tree** with the uninformed algorithms **BFS**, **DFS** and **IDDFS**. The shared code is in `search_tree.py`. Each node stores its parent, the action that created it and its depth, so the tree can be printed and the solution path read back from the goal to the root.

Every program prints the first levels of the tree like this (`#k` = the k-th node expanded):
```
#1 413/726/580
|-- #2 [Up] 413/720/586
|   |-- #4 [Up] 410/723/586
|   |-- [Down] 413/726/580 (repeated)
|   `-- #5 [Left] 413/702/586
`-- #3 [Left] 413/726/508
    |-- #6 [Up] 413/706/528
    |-- #7 [Left] 413/726/058
    `-- [Right] 413/726/580 (repeated)
```

## Algorithms (`search_tree.py`)
| | Frontier | Repeated states | Finds shortest path | Memory |
|---|---|---|---|---|
| **BFS** | FIFO queue, goal test when a node is generated | skipped (explored + frontier set) | yes | `O(b^d)` |
| **DFS** | LIFO stack, optional depth limit | skipped (explored set) | no | `O(b·m)` |
| **IDDFS** | depth-limited DFS with limit 0, 1, 2, … | not repeated on the current path | yes | `O(b·d)` |

---

## 1. 8-Puzzle (`eight_puzzle.py`)

| Part | Definition |
|---|---|
| **State** | The 3×3 board, a tuple of 9 numbers read row by row, `0` = blank |
| **Initial state** | A given board (presets: easy 2 moves, medium 8, hard 14, hardest 31) |
| **Actions** | Move the blank `Up`, `Down`, `Left` or `Right` (if it stays on the board) |
| **Goal test** | `1 2 3 / 4 5 6 / 7 8 _` |
| **Path cost** | 1 per move |

- **Representation:** variables = the 9 cells, domain `{0..8}`, constraint = all different (a permutation).
- **Objective function:** number of misplaced tiles, `f = Σ [tile i not in its goal cell]`. `f = 0` ⇔ goal.
- **Landscape:** `9! = 362 880` boards, but only half (`181 440`) can reach the goal (the parity of inversions never changes). Branching factor 2–4, about 2.67 on average. Every solvable board needs at most 31 moves.

### Results
| Start | BFS | DFS | IDDFS |
|---|---|---|---|
| easy (2) | 16 nodes, 2 moves | 7 456 nodes, 2 602 moves | 22 nodes, 2 moves |
| medium (8) | 407 nodes, 8 moves | 475 729 nodes, 52 212 moves | 941 nodes, 8 moves |
| hard (14) | 5 536 nodes, 14 moves | 433 708 nodes, 94 210 moves | 18 671 nodes, 14 moves |
| hardest (31) | 483 564 nodes, 31 moves (0.6 s) | 406 615 nodes, 107 823 moves | stopped at 3 000 000 nodes |

BFS and IDDFS always return the **shortest** solution. DFS returns the first solution it reaches, which is absurdly long. IDDFS uses almost no memory but repeats work; for depth 31 the repeats blow up.

---

## 2. Missionaries and Cannibals (`missionaries_cannibals.py`)

| Part | Definition |
|---|---|
| **State** | `(M, C, B)`: missionaries and cannibals on the left bank, boat side `L`/`R` |
| **Initial state** | `(3, 3, L)` |
| **Actions** | Carry 1 or 2 people across: `1M`, `2M`, `1C`, `2C`, `1M1C` |
| **Constraint** | On each bank missionaries ≥ cannibals, unless there are no missionaries there |
| **Goal test** | `(0, 0, R)` |
| **Path cost** | 1 per crossing |

- **Objective function:** people still on the left bank, `f = M + C`. `f = 0` ⇔ goal.
- **Landscape:** `4 · 4 · 2 = 32` states, 20 of them safe. A tiny space, but full of loops (every crossing can be undone), so repeated-state checking matters.
- **Results:** BFS solves it with **11 crossings**, generating 29 nodes (14 of them repeats). DFS: 27 nodes, also 11 crossings. IDDFS: 295 nodes over 12 iterations. With 4 + 4 people and a boat of 2 the search proves there is **no solution**. With 5 + 5 and a boat of 3 it takes 11 crossings.

Search tree, BFS, first 4 levels. `B|` / `|B` shows which bank the boat is on. Most branches end in a repeated state, because the move just undoes the previous crossing:
```
#1 3M3C B| 0M0C
|-- #2 [1C ->] 3M2C |B 0M1C
|   `-- [1C <-] 3M3C B| 0M0C (repeated)
|-- #3 [2C ->] 3M1C |B 0M2C
|   |-- #5 [1C <-] 3M2C B| 0M1C
|   |   |-- [1C ->] 3M1C |B 0M2C (repeated)
|   |   |-- #6 [2C ->] 3M0C |B 0M3C
|   |   |   |-- #7 [1C <-] 3M1C B| 0M2C
|   |   |   `-- [2C <-] 3M2C B| 0M1C (repeated)
|   |   `-- [1M ->] 2M2C |B 1M1C (repeated)
|   `-- [2C <-] 3M3C B| 0M0C (repeated)
`-- #4 [1M1C ->] 2M2C |B 1M1C
    |-- [1M <-] 3M2C B| 0M1C (repeated)
    `-- [1M1C <-] 3M3C B| 0M0C (repeated)
```

---

## 3. Rotating Workforce Scheduling (`rotating_workforce.py`)
`n` employees share one rotating plan of `n` weeks: employee 1 works week 1, then week 2, and so on, wrapping around. The `n × 7` table is therefore one **cyclic** sequence of `7n` days.

| Part | Definition |
|---|---|
| **State** | The table filled up to some day (row by row) |
| **Initial state** | Empty table |
| **Actions** | Give the next day a shift `D` (day), `A` (afternoon), `N` (night) or `-` (off) that keeps every constraint |
| **Goal test** | Table full and the wrap-around (last week → first week) also valid |
| **Path cost** | 1 per filled day. Every solution is at depth `7n` |

- **Constraints:**
  - **demand:** each weekday needs exactly the given number of people on each shift
  - **rest:** `N→D`, `N→A` and `A→D` are forbidden
  - **blocks:** 2–6 work days in a row, 1–3 days off in a row (cyclic)
- **Instances:** `four` = 4 employees, 1 person per shift every day. `five` = 5 employees, two on the day shift on weekdays, lighter weekends.
- **Objective function:** `f` = missed demand + forbidden shift changes. `f = 0` ⇔ valid plan.
- **Landscape (`four`):** `4^28 ≈ 7.2·10¹⁶` tables. Respecting only the daily demand leaves `24^7 ≈ 4.6·10⁹`.

Search tree, DFS, first 3 levels. Each level fills one more day. Only shifts that keep the constraints become children, so the branching factor is at most 4 and usually less:
```
#1 (empty)
|-- #2 [W1 Mon=D] D
|   |-- #3 [W1 Tue=D] DD
|   |   |-- #4 [W1 Wed=D] DDD
|   |   |-- [W1 Wed=A] DDA
|   |   |-- [W1 Wed=N] DDN
|   |   `-- [W1 Wed=-] DD-
|   |-- [W1 Tue=A] DA
|   |-- [W1 Tue=N] DN
|   `-- [W1 Tue=-] D-
|-- [W1 Mon=A] A
|-- [W1 Mon=N] N
`-- [W1 Mon=-] -
```

### Results (`four`)
| Algorithm | Result |
|---|---|
| DFS (= backtracking) | solved, 90 088 nodes, 0.4 s |
| BFS | stopped at 2 000 000 nodes, frontier of 770 872 partial tables |
| IDDFS | stopped at 2 000 000 nodes (reached limit 14 of 28) |

```
        Mon Tue Wed Thu Fri Sat Sun
week 1   D   D   D   D   D   -   D
week 2   A   A   A   A   -   D   A
week 3   N   N   N   -   A   A   N
week 4   -   -   -   N   N   N   -
```

Here every goal is at the maximum depth and nothing is gained by searching level by level. BFS runs out of memory and IDDFS repeats ever bigger trees, while DFS goes straight down and backtracks. This is the same lesson as the Latin square in Task 3.

## How to run
```bash
cd 04_search_trees
python3 eight_puzzle.py --level hard --algo all
python3 eight_puzzle.py --start 123405786 --tree-depth 3
python3 missionaries_cannibals.py --algo all
python3 rotating_workforce.py --instance four --algo all
```
