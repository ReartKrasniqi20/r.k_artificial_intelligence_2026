# Artificial Intelligence 2026/27 – Assignments

Solutions for the three semester assignments of the **Artificial Intelligence** course (2026/27). The assignment texts are in the professor's repository [adrianymeri/Artificial-Intelligence-2026](https://github.com/adrianymeri/Artificial-Intelligence-2026).

Every assignment has its own folder with the Python code, a README per task and a web UI. Everything uses the Python standard library only.

| Assignment | Topic | Tasks | Main result |
|---|---|---|---|
| [**Detyra 1**](Detyra1/README.md) | Uninformed search (BFS, DFS, IDDFS + backtracking) | Social Golfers, Sudoku, Latin Square, search trees (8-Puzzle, Missionaries & Cannibals, Rotating Workforce) | 32 golfers scheduled for 7 weeks; the hardest Sudoku solved with BFS in about 2 s |
| [**Detyra 2**](Detyra2/README.md) | Informed search, SAT, CSP, metaheuristics | Blocked N-Queens (A*), guest seating (SAT), Killer Sudoku (CSP), ESA Torso Decompositions | Admissible heuristic solves 20×20 N-Queens with 103 nodes; torso hypervolume 99.9998 % of the ESA winner |
| [**Detyra 3**](Detyra3/README.md) | Game theory: MiniMax with Alpha-Beta Pruning | Chess endgame `8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8`, White and Black to move | Best moves Qxd5 (White) and Qxd4 (Black); Alpha-Beta gives the same result with 96–99 % fewer nodes |

## Structure
```
Detyra1/   uninformed search   01_social_golfers/ 02_sudoku/ 03_latin_square/ 04_search_trees/ ui/
Detyra2/   informed search     01_blocked_queens/ 02_sat_seating/ 03_killer_sudoku/ 04_torso_decompositions/ ui/
Detyra3/   MiniMax, Alpha-Beta chess_engine/ minimax_chess.py benchmark.py test_engine.py results/ ui/
```

Every problem is described in the same way: **model**, **representation**, **objective function** (or evaluation function), **landscape** (size of the search space or game tree) and **algorithm** with real results.

## How to run
Python 3.8+, nothing to install.
```bash
cd Detyra1 && python3 ui/server.py    # web UI of Detyra 1, opens http://localhost:8000
cd Detyra2 && python3 ui/server.py    # web UI of Detyra 2
cd Detyra3 && python3 ui/server.py    # web UI of Detyra 3
```
Each task can also be run from the command line; the commands are in the README of every folder.
