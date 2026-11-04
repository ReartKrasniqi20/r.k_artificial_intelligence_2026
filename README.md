# r.k_uninformed_search_techniques

Solutions for **Detyra 1 – Uninformed Search Techniques** (Artificial Intelligence 2026/27).

Each task folder contains the Python code and a `README.md` covering the required parts:
**model**, **representation** (variables, domains, constraints), **objective function**, **landscape** (search space size), and the **search algorithm** with results.

| # | Task | Algorithm | Folder | Status |
|---|---|---|---|---|
| 1 | Social Golfers Problem | DFS + Backtracking | [`01_social_golfers/`](01_social_golfers/) | Done |
| 2 | Sudoku Solver (Easy / Medium / Hard) | BFS + Backtracking | [`02_sudoku/`](02_sudoku/) | Done |
| 3 | Latin Square | IDDFS + Backtracking | [`03_latin_square/`](03_latin_square/) | Done |
| 4 | Search Trees (8-Puzzle, Missionaries & Cannibals, Rotating Workforce Scheduling) | Search tree construction (BFS / DFS / IDDFS) | [`04_search_trees/`](04_search_trees/) | Done |

## Requirements
Python 3.8+. Standard library only, nothing to install.

## Quick start
```bash
python3 01_social_golfers/social_golfers.py 8 4 --max   # 32 golfers: how many weeks?
python3 01_social_golfers/social_golfers.py 8 4 7       # g s w
python3 02_sudoku/sudoku.py                  # solves easy, medium and hard
python3 02_sudoku/sudoku.py --algo both      # BFS vs DFS backtracking
python3 03_latin_square/latin_square.py 5    # IDDFS
python3 03_latin_square/latin_square.py 5 --algo both
cd 04_search_trees
python3 eight_puzzle.py --level hard --algo all
python3 missionaries_cannibals.py --algo all
python3 rotating_workforce.py --algo all
```

## Web UI
```bash
python3 ui/server.py                         # opens http://localhost:8000
```
One page with a tab per task:
- **Social Golfers:** pick an instance or set g, s, w. Shows the schedule and a "who played with whom" matrix.
- **Sudoku:** pick easy/medium/hard or type your own puzzle, solve with BFS, DFS or both.
- **Latin Square:** choose n, solve with IDDFS, DFS or both (shows every IDDFS depth iteration).
- **Search Trees:** 8-Puzzle, Missionaries & Cannibals or Rotating Workforce with BFS, DFS, IDDFS or all three. Draws the search tree, lets you browse every node and steps through the solution.

Each run shows the landscape, the search statistics and the objective f.
