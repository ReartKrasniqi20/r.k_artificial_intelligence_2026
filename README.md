# r.k_uninformed_search_techniques

Solutions for **Detyra 1 – Uninformed Search Techniques** (Artificial Intelligence 2026/27).

Each task folder contains the Python code and a `README.md` covering the required parts:
**model**, **representation** (variables, domains, constraints), **objective function**, **landscape** (search space size), and the **search algorithm** with results.

| # | Task | Algorithm | Folder | Status |
|---|---|---|---|---|
| 1 | Social Golfers Problem | DFS + Backtracking | `01_social_golfers/` | To do |
| 2 | Sudoku Solver (Easy / Medium / Hard) | BFS + Backtracking | [`02_sudoku/`](02_sudoku/) | Done |
| 3 | Latin Square | IDDFS + Backtracking | [`03_latin_square/`](03_latin_square/) | Done |
| 4 | Search Trees (8-Puzzle, Missionaries & Cannibals, Rotating Workforce Scheduling) | Search tree construction | `04_search_trees/` | To do |

## Requirements
Python 3.8+. Standard library only, nothing to install.

## Quick start
```bash
python3 02_sudoku/sudoku.py                  # solves easy, medium and hard
python3 02_sudoku/sudoku.py --algo both      # BFS vs DFS backtracking
python3 03_latin_square/latin_square.py 5    # IDDFS
python3 03_latin_square/latin_square.py 5 --algo both
```

## Web UI
```bash
python3 ui/server.py                         # opens http://localhost:8000
```
Sudoku tab: pick easy/medium/hard or type your own puzzle, solve with BFS, DFS or both.
Latin Square tab: choose n, solve with IDDFS, DFS or both (shows every IDDFS depth iteration).
Each run shows the landscape, nodes expanded/generated, time and the objective f.
