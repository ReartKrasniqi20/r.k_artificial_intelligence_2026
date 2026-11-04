# r.k_uninformed_search_techniques

Solutions for **Detyra 1 – Uninformed Search Techniques** (Artificial Intelligence 2026/27).

Four problems are solved with **uninformed search**: algorithms that don't know how far a state is from the goal and only explore the search tree systematically. Each task has its own folder with the Python code and a README that covers what the assignment asks for: the **model**, the **representation** (variables, domains, constraints), the **objective function**, the **landscape** (size of the search space) and the **search algorithm** with results.

## The tasks

### 1. Social Golfers Problem – DFS + backtracking
32 golfers play once a week in groups of 4. For how many weeks can they play so that no two golfers are in the same group twice?
- The schedule is filled slot by slot. A golfer is placed only if he hasn't met anyone already in the group. A dead end undoes the last placement.
- Symmetry breaking (fixed first week, sorted groups and weeks) and a fail-first choice of golfer keep the tree small.
- **Answer:** DFS schedules the 32 golfers for **7 weeks** in about 0.6 s. The upper bound is 10 weeks (each golfer meets 3 new players a week and there are only 31 others).
- [`01_social_golfers/`](01_social_golfers/)

### 2. Sudoku Solver – BFS + backtracking
Solves Easy, Medium and Hard puzzles (Hard is Arto Inkala's "world's hardest Sudoku").
- BFS explores the partial grids level by level. Digits that break a rule never enter the queue, so dead branches are dropped.
- The empty cell with the fewest legal digits is filled first, which keeps the queue small.
- **Result:** Hard is solved in about 2 s with 24 881 nodes expanded. Easy needs no guessing at all.
- [`02_sudoku/`](02_sudoku/)

### 3. Latin Square – IDDFS + backtracking
Builds an `n × n` grid where every number `1..n` appears once in each row and column.
- IDDFS runs depth-limited DFS with limit 0, 1, 2, … until a full grid appears at depth `n²`.
- **Result:** `n = 5` needs 13.5 million nodes with IDDFS but only 37 with plain backtracking, because every solution lies at the maximum depth.
- [`03_latin_square/`](03_latin_square/)

### 4. Search Trees – 8-Puzzle, Missionaries & Cannibals, Rotating Workforce Scheduling
The search tree of each problem is constructed with BFS, DFS and IDDFS. Every node keeps its parent, action and depth, so the tree is printed and the solution path read back from the goal.
- **8-Puzzle:** BFS and IDDFS find the shortest solution. DFS returns solutions tens of thousands of moves long.
- **Missionaries & Cannibals:** solved in 11 crossings. 4 + 4 with a boat of 2 is shown to have no solution.
- **Rotating Workforce:** DFS builds a valid cyclic shift plan in 0.4 s. BFS and IDDFS run out of nodes.
- [`04_search_trees/`](04_search_trees/)

## How every problem is described
| Part | Meaning | Example (Sudoku) |
|---|---|---|
| **Model** | state, initial state, actions, goal test, path cost | a partially filled grid; an action writes one legal digit |
| **Representation** | variables, domains, constraints | one variable per empty cell, domain `1..9`, *all different* in each row, column and box |
| **Objective function** | a number that is 0 exactly for a solution | `f = Σ (9 − distinct digits)` over the 27 units |
| **Landscape** | how big the search space is | `9^60 ≈ 1.8·10⁵⁷` fillings for the Hard puzzle |
| **Algorithm** | the required uninformed search, with results | BFS + backtracking: 24 881 nodes |

## The algorithms
| Algorithm | Frontier | Complete | Shortest solution | Memory | Used in |
|---|---|---|---|---|---|
| **BFS** | FIFO queue | yes | yes | `O(b^d)` | Sudoku, Search Trees |
| **DFS + backtracking** | stack / recursion | yes (finite tree) | no | `O(b·d)` | Social Golfers, comparison in Sudoku & Latin Square, Search Trees |
| **IDDFS** | depth-limited DFS, limit 0, 1, 2, … | yes | yes | `O(b·d)` | Latin Square, Search Trees |

`b` = branching factor, `d` = depth of the solution.

**Backtracking** is used in all of them: a value that breaks a rule never becomes a child node, and when a branch has no legal move the search goes back and tries the next option.

## What the results show
- **Problems where every solution is at the bottom of the tree** (Sudoku, Latin Square, Social Golfers, Rotating Workforce): BFS and IDDFS gain nothing from searching level by level. BFS has to hold huge frontiers and IDDFS repeats the upper levels in every round, while DFS + backtracking goes straight down. The Latin square makes this clearest: 37 nodes with DFS against 13.5 million with IDDFS.
- **Problems where a short solution exists** (8-Puzzle, Missionaries & Cannibals): this is where BFS and IDDFS shine, because they return the shortest path. DFS finds *a* solution, but it can be absurdly long (over 100 000 moves for the 8-puzzle).
- **Pruning matters more than the algorithm.** Choosing the most constrained cell (Sudoku), breaking symmetries and trying the most constrained golfer first (Social Golfers) shrink the trees by orders of magnitude.

## Project structure
```
01_social_golfers/   social_golfers.py         DFS + backtracking, --max finds the most weeks
02_sudoku/           sudoku.py                 BFS + backtracking, Easy / Medium / Hard
03_latin_square/     latin_square.py           IDDFS + backtracking
04_search_trees/     search_tree.py            shared BFS / DFS / IDDFS that record the tree
                     eight_puzzle.py
                     missionaries_cannibals.py
                     rotating_workforce.py
ui/                  server.py, index.html     web interface for all four tasks
```

## Requirements
Python 3.8+. Standard library only, nothing to install.

## How to run
```bash
# 1. Social Golfers
python3 01_social_golfers/social_golfers.py 8 4 --max   # 32 golfers: how many weeks?
python3 01_social_golfers/social_golfers.py 8 4 7       # g s w

# 2. Sudoku
python3 02_sudoku/sudoku.py                  # solves easy, medium and hard
python3 02_sudoku/sudoku.py --algo both      # BFS vs DFS backtracking

# 3. Latin Square
python3 03_latin_square/latin_square.py 5    # IDDFS
python3 03_latin_square/latin_square.py 5 --algo both

# 4. Search Trees
cd 04_search_trees
python3 eight_puzzle.py --level hard --algo all
python3 missionaries_cannibals.py --algo all
python3 rotating_workforce.py --algo all
```

## Web UI
```bash
python3 ui/server.py                         # opens http://localhost:8000
```
One page with a tab per task. The page runs the same Python solvers, so the numbers match the command line.
- **Social Golfers:** pick an instance or set g, s, w. Shows the schedule and a "who played with whom" matrix. **Find most weeks** answers the 32-golfer question.
- **Sudoku:** pick easy/medium/hard or type your own puzzle, solve with BFS, DFS or both.
- **Latin Square:** choose n, solve with IDDFS, DFS or both (shows every IDDFS depth iteration).
- **Search Trees:** 8-Puzzle, Missionaries & Cannibals or Rotating Workforce with BFS, DFS, IDDFS or all three. Draws the search tree, lets you browse every node and steps through the solution.

Each run shows the result, the search statistics, the landscape and the objective f. A run stops after 30 s (60 s for Social Golfers).

## Assumptions
The assignment leaves a few things open. These choices were made:
- **Rotating Workforce Scheduling** has no instance in the assignment. Two instances (4 and 5 employees) with common rules were used: daily demand per shift, no N→D, N→A or A→D because of rest time, 2–6 work days and 1–3 days off in a row.
- **Search Trees** names no algorithm. The trees are built with the three uninformed algorithms of the course (BFS, DFS, IDDFS) so they can be compared.
- **Sudoku and Latin Square** also run DFS backtracking, but only as a comparison next to the required BFS and IDDFS.
