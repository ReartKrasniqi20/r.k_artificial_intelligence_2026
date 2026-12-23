# Detyra 3 – Game Theory: MiniMax with Alpha-Beta Pruning (Chess)

Solution for **Detyra 3** (Artificial Intelligence 2026/27, [assignment](https://github.com/adrianymeri/Artificial-Intelligence-2026/blob/main/Detyra3.md)). It builds on [Detyra 1](../Detyra1/README.md) (uninformed search) and [Detyra 2](../Detyra2/README.md) (informed search, CSP, SAT, metaheuristics).

In Detyra 1 and 2 there was one agent searching for a goal. Here there are **two players with opposite goals**: every move of White is answered by the best move of Black. The search tree is a **game tree**, and the algorithm is **MiniMax**, sped up with **Alpha-Beta Pruning**. Everything is written from scratch in Python (standard library only): the chess rules, the evaluation function, both search algorithms, the benchmark with its charts, and a web UI.

## The position
```text
8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1

    a   b   c   d   e   f   g   h
  +---+---+---+---+---+---+---+---+
8 |   |   |   |   |   |   |   |   |
7 |   |   |   |   |   | p | k |   |      White: Kg2, Qf3, pawns d4, f2
6 |   |   |   |   |   |   | p |   |      Black: Kg7, Qd5, pawns f7, g6
5 |   |   |   | q |   |   |   |   |
4 |   |   |   | P |   |   |   |   |      Material is equal: 900 + 2·100 each
3 |   |   |   |   |   | Q |   |   |
2 |   |   |   |   |   | P | K |   |
1 |   |   |   |   |   |   |   |   |
    a   b   c   d   e   f   g   h
```
The key feature: the two queens stand on the same diagonal **d5–e4–f3–g2**, and the white king is at the end of it.
- The **white queen is pinned**: it may only move along the diagonal (`Qe4`, `Qxd5`), or White's king would be in check. So White has only **8 legal moves**.
- Whoever is on move can capture the other queen. For White, `Qxd5` wins the queen *for free* (nothing black defends d5). For Black, `Qxf3+` is only a **trade**, because the white king on g2 recaptures (`Kxf3`). Black has **28 legal moves**.

So the two scenarios are very different, which is what the analysis shows.

## 1. Model
| Part | Definition |
|---|---|
| **State** | the board (pieces on squares), the side to move, castling rights, en-passant square, move counters (everything a FEN string holds) |
| **Players** | **MAX = White** (wants a high score), **MIN = Black** (wants a low score) |
| **Actions** | the legal chess moves of the side to move (`board.legal_moves()`) |
| **Transition** | `push(move)` plays a move, `pop()` takes it back (make / unmake, no copying) |
| **Terminal test** | no legal moves: **checkmate** if the side to move is in check, otherwise **stalemate** |
| **Utility** | checkmate = `±(100 000 − ply)` (a faster mate is worth more), stalemate = 0 |
| **Cut-off test** | the depth limit (in plies = half-moves). At the cut-off the **evaluation function** estimates the utility |

## 2. Representation
`chess_engine/board.py`, a complete move generator (checks, pins, castling, en passant, promotion).
- **10×12 mailbox**: the 8×8 board inside a frame of off-board squares, so a sliding piece (queen, rook, bishop) stops as soon as it steps on the frame. No bounds checks are needed.
- Pieces are integers: `+1..+6` White pawn..king, `−1..−6` Black, `0` empty.
- A move is a tuple `(from, to, promotion, flag)`.
- **Legal moves** = pseudo-legal moves that don't leave the own king attacked (play the move, test `attacked(king)`, take it back).
- The generator is checked with **perft** (the number of move sequences of length *d*) on the 5 standard test positions of chessprogramming.org: all counts match (`python3 test_engine.py`).

## 3. Evaluation function
`chess_engine/evaluation.py`. A score in **centipawns from White's point of view** (+100 = White is a pawn ahead). It covers the four elements the assignment asks for:

| # | Element | How it is computed |
|:-:|---|---|
| 1 | **Material** | P 100, N 320, B 330, R 500, Q 900 |
| 2 | **Position of the pieces** | piece-square tables (PST): a bonus or malus per piece and square, e.g. central knights, advanced pawns. The king has a middlegame table (hide in the corner) and an endgame table (walk to the centre), blended by the **game phase** (non-pawn material left: 24 = full board, 0 = pawns only) |
| 3 | **King safety** | pawn shield in front of the king (+12 per pawn), open files next to the king (−15), enemy attacks on the squares around the king (−8 each), enemy queen close to the king (−4 per step closer than 7), in check (−25). Counted only while the opponent still has a queen or rook |
| 4 | **Positional advantage** | mobility (squares the pieces reach), pawn structure (doubled −15, isolated −12, **passed pawns** +10 … +100 the closer they are to promotion), bishop pair +30, tempo +10 for the side to move |

```
eval = Σ_White(terms) − Σ_Black(terms)
```
For the start position the score is exactly `+10` (the tempo only), as it should be for a symmetric position. The assignment position (`python3 minimax_chess.py --eval --depth 1`):

| Term | White | Black | Difference |
|---|---:|---:|---:|
| Material | 1100 | 1100 | 0 |
| Piece position (PST) | 21 | −4 | +25 |
| King safety | −39 | −26 | −13 |
| Mobility | 17 | 20 | −3 |
| Pawn structure | 1 | 0 | +1 |
| Tempo | 10 / 0 | 0 / 10 | ±10 |
| **Total** | | | **+20** (White to move), **0** (Black to move) |

Statically the position is balanced. The static score can't see that one queen is hanging: that is what the search is for.

## 4. Landscape (size of the game tree)
| | White to move | Black to move |
|---|---:|---:|
| Legal moves at the root | 8 (queen pinned) | 28 |
| Nodes of the full tree, depth 4 (= MiniMax nodes) | 109 986 | 289 748 |
| Nodes of the full tree, depth 5 | 2 373 529 | 6 938 728 |
| Average branching factor `b` (nodes(5) / nodes(4)) | ≈ 22 | ≈ 24 |

MiniMax visits the **whole** tree, `O(b^d)` nodes: every extra ply multiplies the work by about 22–24. Alpha-Beta with perfect move ordering visits about `O(b^(d/2))`, which means it can search about **twice as deep** in the same time.

## 5. The algorithms
`chess_engine/search.py`.

**MiniMax** (AIMA ch. 5):
```
minimax(s, depth) = eval(s)                                 if depth = 0
                  = utility(s)                              if s is checkmate / stalemate
                  = max_{m} minimax(result(s, m), depth−1)  if White (MAX) to move
                  = min_{m} minimax(result(s, m), depth−1)  if Black (MIN) to move
```
It returns the value of the position and the **principal variation** (PV): the line where both sides play their best moves. MiniMax also records the exact value of every root move.

**Alpha-Beta Pruning** computes the same value but cuts off branches that cannot change the decision.
- `α` = the best value MAX is already sure of on the path to the root, `β` = the best value MIN is sure of.
- At a MAX node: when a move reaches `v ≥ β`, stop (**β cut-off**). MIN above already has a better option and will never allow this node.
- At a MIN node: when a move reaches `v ≤ α`, stop (**α cut-off**).
- The root is searched with `(α, β) = (−∞, +∞)`, so the root value and the best move are exact.

Both algorithms visit the moves **in the same order**, and both keep the *first* best move (strict `>` / `<`), so Alpha-Beta returns **the same best move** as MiniMax, not just the same value. This is checked at every depth.

**Alpha-Beta + move ordering** (extra): the same Alpha-Beta, but captures are tried first, sorted by *most valuable victim, least valuable attacker* (MVV-LVA), then promotions. Good moves first means early cut-offs. The value is still exactly the MiniMax value (the best move may differ only between moves of equal value).

**What is counted**
- **Nodes explored**: every position the search visits (root, inner nodes and leaves), the same rule for every algorithm.
- **Execution time**: wall-clock time of the search (`time.perf_counter`). A run shorter than 1 s is repeated 3 times and the fastest is kept.
- **Best move, Evaluation score, PV**: in SAN notation (`Qxd5`, `Qxf3+`), the score in pawns (`+10.05` = White is ~10 pawns ahead).

## 6. Results
Real results of `python3 benchmark.py --depth 5 --ab-depth 6` (Python 3.14, one CPU core). Every run is saved in [`results/benchmark.json`](results/benchmark.json). The time of a run depends on the machine; the nodes, the best move, the score and the PV don't.

### Best move for both players
| Scenario | Best Move | Evaluation Score (depth 4) | Principal Variation (depth 4) | Nodes (MiniMax / Alpha-Beta) | Time (MiniMax / Alpha-Beta) |
|---|:---:|---:|---|---:|---:|
| **White to move** | **Qxd5** | +10.05 | 1. Qxd5 Kg8 2. Kf3 Kh7 | 109 986 / 2 671 | 6 460 ms / 151 ms |
| **Black to move** | **Qxd4** | −0.99 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 | 289 748 / 11 581 | 16 979 ms / 684 ms |

- **White to move: `1. Qxd5`** at every depth. The pinned queen captures the black queen, which nobody can recapture. White is a queen up (score ≈ +10, i.e. about 10 pawns): a won game.
- **Black to move: `1... Qxd4`** from depth 3 on. Black's queen is attacked and must act. It takes the free pawn on d4 (nothing white defends it) and keeps the queens on the board, with an extra pawn and threats against f2 and the white king (score −1, Black is about a pawn better). The alternative `1... Qxf3+ 2. Kxf3` only trades the queens into an equal pawn endgame.

### The assignment's table (depth 1–4)
| Search Depth | Algorithm | Nodes Explored<br>White / Black | Execution Time (ms)<br>White / Black | Best Move<br>White / Black |
|:---:|:---|---:|---:|:---:|
| **1** | MiniMax    | 9 / 29 | 0.5 / 1.7 | Qxd5 / Qxf3+ |
| **1** | Alpha-Beta | 9 / 29 | 0.5 / 1.7 | Qxd5 / Qxf3+ |
| **2** | MiniMax    | 214 / 508 | 12.8 / 29.8 | Qxd5 / Qg5+ |
| **2** | Alpha-Beta | 52 / 156 | 3.1 / 9.3 | Qxd5 / Qg5+ |
| **3** | MiniMax    | 4 547 / 12 720 | 267 / 745 | Qxd5 / Qxd4 |
| **3** | Alpha-Beta | 433 / 2 378 | 25.0 / 139 | Qxd5 / Qxd4 |
| **4** | MiniMax    | 109 986 / 289 748 | 6 460 / 16 979 | Qxd5 / Qxd4 |
| **4** | Alpha-Beta | 2 671 / 11 581 | 151 / 684 | Qxd5 / Qxd4 |

### Charts
![Nodes explored per depth](results/nodes.svg)

![Execution time per depth](results/time.svg)

### Full tables (depth 1–6, with score, PV and the improvement)

#### White to move

| Search Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:---:|:---|---:|---:|:---:|---:|:---|
| **1** | MiniMax | 9 | 0.5 | Qxd5 | +9.62 | 1. Qxd5 |
| **1** | Alpha-Beta | 9 | 0.5 | Qxd5 | +9.62 | 1. Qxd5 |
| **1** | Alpha-Beta + ordering | 9 | 0.5 | Qxd5 | +9.62 | 1. Qxd5 |
| **2** | MiniMax | 214 | 12.8 | Qxd5 | +9.71 | 1. Qxd5 Kh7 |
| **2** | Alpha-Beta | 52 | 3.1 | Qxd5 | +9.71 | 1. Qxd5 Kh7 |
| **2** | Alpha-Beta + ordering | 25 | 1.5 | Qxd5 | +9.71 | 1. Qxd5 Kh7 |
| **3** | MiniMax | 4,547 | 267 | Qxd5 | +10.19 | 1. Qxd5 f6 2. Qf7+ |
| **3** | Alpha-Beta | 433 | 25.0 | Qxd5 | +10.19 | 1. Qxd5 f6 2. Qf7+ |
| **3** | Alpha-Beta + ordering | 84 | 4.5 | Qxd5 | +10.19 | 1. Qxd5 f6 2. Qf7+ |
| **4** | MiniMax | 109,986 | 6,460 | Qxd5 | +10.05 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| **4** | Alpha-Beta | 2,671 | 151 | Qxd5 | +10.05 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| **4** | Alpha-Beta + ordering | 406 | 18.6 | Qxd5 | +10.05 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| **5** | MiniMax | 2,373,529 | 137,955 | Qxd5 | +11.01 | 1. Qxd5 f6 2. Qd6 Kh7 3. Qxf6 |
| **5** | Alpha-Beta | 23,450 | 1,350 | Qxd5 | +11.01 | 1. Qxd5 f6 2. Qd6 Kh7 3. Qxf6 |
| **5** | Alpha-Beta + ordering | 2,526 | 123 | Qxd5 | +11.01 | 1. Qxd5 f6 2. Qd6 Kh7 3. Qxf6 |
| **6** | Alpha-Beta | 133,013 | 7,578 | Qxd5 | +10.18 | 1. Qxd5 Kg8 2. Qe5 Kf8 3. Kf3 Kg8 |
| **6** | Alpha-Beta + ordering | 9,161 | 375 | Qxd5 | +10.18 | 1. Qxd5 Kg8 2. Qe5 Kf8 3. Kf3 Kg8 |

**Improvement of Alpha-Beta over MiniMax (White to move)**

| Depth | MiniMax nodes | Alpha-Beta nodes | nodes saved | speed-up | + ordering nodes | saved | speed-up | same value & move |
|:---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 1 | 9 | 9 | 0.0% | 1.0× | 9 | 0.0% | 1.0× | yes |
| 2 | 214 | 52 | 75.7% | 4.1× | 25 | 88.3% | 8.5× | yes |
| 3 | 4,547 | 433 | 90.5% | 10.7× | 84 | 98.2% | 59.0× | yes |
| 4 | 109,986 | 2,671 | 97.6% | 42.8× | 406 | 99.6% | 346.8× | yes |
| 5 | 2,373,529 | 23,450 | 99.0% | 102.2× | 2,526 | 99.9% | 1121.9× | yes |

**Effective branching factor** `b* = nodes(d) / nodes(d-1)` (White to move)

| Depth | MiniMax | Alpha-Beta | Alpha-Beta + ordering |
|:---:|---:|---:|---:|
| 2 | 23.8 | 5.8 | 2.8 |
| 3 | 21.2 | 8.3 | 3.4 |
| 4 | 24.2 | 6.2 | 4.8 |
| 5 | 21.6 | 8.8 | 6.2 |
| 6 | – | 5.7 | 3.6 |

#### Black to move

| Search Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:---:|:---|---:|---:|:---:|---:|:---|
| **1** | MiniMax | 29 | 1.7 | Qxf3+ | -9.75 | 1... Qxf3+ |
| **1** | Alpha-Beta | 29 | 1.7 | Qxf3+ | -9.75 | 1... Qxf3+ |
| **1** | Alpha-Beta + ordering | 29 | 1.7 | Qxf3+ | -9.75 | 1... Qxf3+ |
| **2** | MiniMax | 508 | 29.8 | Qg5+ | +0.10 | 1... Qg5+ 2. Kf1 |
| **2** | Alpha-Beta | 156 | 9.3 | Qg5+ | +0.10 | 1... Qg5+ 2. Kf1 |
| **2** | Alpha-Beta + ordering | 90 | 5.5 | Qg5+ | +0.10 | 1... Qg5+ 2. Kf1 |
| **3** | MiniMax | 12,720 | 745 | Qxd4 | -2.56 | 1... Qxd4 2. Kh1 Qxf2 |
| **3** | Alpha-Beta | 2,378 | 139 | Qxd4 | -2.56 | 1... Qxd4 2. Kh1 Qxf2 |
| **3** | Alpha-Beta + ordering | 819 | 47.0 | Qxd4 | -2.56 | 1... Qxd4 2. Kh1 Qxf2 |
| **4** | MiniMax | 289,748 | 16,979 | Qxd4 | -0.99 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| **4** | Alpha-Beta | 11,581 | 684 | Qxd4 | -0.99 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| **4** | Alpha-Beta + ordering | 3,099 | 188 | Qxd4 | -0.99 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| **5** | MiniMax | 6,938,728 | 407,281 | Qxd4 | -2.58 | 1... Qxd4 2. Qc6 Qd2 3. Kh1 Qxf2 |
| **5** | Alpha-Beta | 129,733 | 7,615 | Qxd4 | -2.58 | 1... Qxd4 2. Qc6 Qd2 3. Kh1 Qxf2 |
| **5** | Alpha-Beta + ordering | 19,782 | 1,189 | Qxd4 | -2.58 | 1... Qxd4 2. Qc6 Qd2 3. Kh1 Qxf2 |
| **6** | Alpha-Beta | 851,301 | 50,353 | Qxd4 | -1.10 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |
| **6** | Alpha-Beta + ordering | 129,236 | 7,789 | Qxd4 | -1.10 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |

**Improvement of Alpha-Beta over MiniMax (Black to move)**

| Depth | MiniMax nodes | Alpha-Beta nodes | nodes saved | speed-up | + ordering nodes | saved | speed-up | same value & move |
|:---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 1 | 29 | 29 | 0.0% | 1.0× | 29 | 0.0% | 1.0× | yes |
| 2 | 508 | 156 | 69.3% | 3.2× | 90 | 82.3% | 5.4× | yes |
| 3 | 12,720 | 2,378 | 81.3% | 5.4× | 819 | 93.6% | 15.8× | yes |
| 4 | 289,748 | 11,581 | 96.0% | 24.8× | 3,099 | 98.9% | 90.4× | yes |
| 5 | 6,938,728 | 129,733 | 98.1% | 53.5× | 19,782 | 99.7% | 342.6× | yes |

**Effective branching factor** `b* = nodes(d) / nodes(d-1)` (Black to move)

| Depth | MiniMax | Alpha-Beta | Alpha-Beta + ordering |
|:---:|---:|---:|---:|
| 2 | 17.5 | 5.4 | 3.1 |
| 3 | 25.0 | 15.2 | 9.1 |
| 4 | 22.8 | 4.9 | 3.8 |
| 5 | 23.9 | 11.2 | 6.4 |
| 6 | – | 6.6 | 6.5 |

## 7. Analysis
**1. Alpha-Beta keeps the optimal result.** At every depth and in both scenarios Alpha-Beta returns *exactly* the MiniMax value and the same best move and PV (last column "same value & move", and `test_engine.py` checks it on more positions). Pruning only skips branches that can't change the decision, so it is not an approximation.

**2. Alpha-Beta explores far fewer nodes.**
| Depth | White: nodes saved | White: faster | Black: nodes saved | Black: faster |
|:---:|---:|---:|---:|---:|
| 2 | 75.7 % | 4× | 69.3 % | 3× |
| 3 | 90.5 % | 11× | 81.3 % | 5× |
| 4 | 97.6 % | 43× | 96.0 % | 25× |
| 5 | 99.0 % | 102× | 98.1 % | 53× |

At depth 5 (Black) MiniMax needs **6.9 million nodes and 6.8 minutes**; Alpha-Beta needs 130 000 nodes and 7.6 s, and with move ordering **19 782 nodes and 1.2 s** (343× faster).

**3. Depth 1 is the only exception.** With one ply every child of the root is a leaf and the root window is `(−∞, +∞)`, so nothing can be cut: all three algorithms visit the same 9 / 29 nodes. Pruning starts at depth 2, where a MIN reply that is already worse than the best move so far ends the branch.

**4. The effect of the depth.** MiniMax grows by a constant factor `b ≈ 22–24` per ply (the branching factor): from 9 nodes at depth 1 to 2.4 million at depth 5. Alpha-Beta grows by an *effective* factor of about 5–15, and with move ordering about 3–6, so **the saving grows with the depth**. The theoretical best case is about `b^(d/2)` (Knuth & Moore): for Black at depth 4 that is about `2·24² ≈ 1 150` leaves, and Alpha-Beta with ordering visits 3 099 nodes, close to the optimum. The effective factor of Alpha-Beta alternates (small at even depths, bigger at odd ones), as the minimal tree `b^⌈d/2⌉ + b^⌊d/2⌋ − 1` predicts. In less time than MiniMax needs for depth 4 (17 s, Black), Alpha-Beta with ordering searches depth 6 (7.8 s).

**5. Move ordering matters.** Alpha-Beta is only as good as the order of the moves. Trying captures first (MVV-LVA) lets the best move be found early, so the other moves are refuted quickly. With ordering, Alpha-Beta visits another 3–10× fewer nodes (depth 4–6).

**6. Deeper search gives better moves (horizon effect).** For Black the best move changes with the depth:
| Depth | Best move | Score | Why |
|:---:|:---:|---:|---|
| 1 | Qxf3+ | −9.75 | sees only that it wins a queen; doesn't see `Kxf3` behind the horizon |
| 2 | Qg5+ | +0.10 | sees the recapture: the trade is just equal, so it saves the queen with check |
| 3–6 | **Qxd4** | −2.56 … −0.99 | finds the free pawn and keeps the pressure |

The scores of Qxd4 swing between odd depths (−2.56, −2.58: the line ends with Black taking `Qxf2` and the recapture is beyond the horizon) and even depths (−0.99, −1.10: White gets the last word). This **odd-even effect** is a typical sign of a fixed-depth search without *quiescence search* (searching captures past the horizon until the position is quiet). Even depths give the more reliable value here.

## Conclusion
- **White to move:** `1. Qxd5`, winning Black's queen (≈ +10). **Black to move:** `1... Qxd4`, winning a pawn while keeping the queens (≈ −1); the queen trade `Qxf3+` only draws the material.
- MiniMax finds the optimal move by exploring the whole tree, `O(b^d)`, which in Python stops being practical after depth 4–5.
- **Alpha-Beta Pruning** returns the *same* optimal move and value, explores **96–99 % fewer nodes** at depth 4–5 and runs 25–100× faster; with move ordering up to 1 100× faster. That allows a deeper search in the same time, and in this position a deeper search is what turns `Qxf3+` (depth 1) into the right `Qxd4`.


## How to run
Python 3.8+. Standard library only, nothing to install.
```bash
cd Detyra3
python3 minimax_chess.py                      # both scenarios, depth 4, all three algorithms
python3 minimax_chess.py --side black --depth 5 --algo alphabeta
python3 minimax_chess.py --eval --depth 1     # explain the evaluation of the position
python3 minimax_chess.py --fen "<FEN>" --side fen --depth 3
python3 benchmark.py                          # the comparison table: MiniMax to depth 4, Alpha-Beta to 6
python3 benchmark.py --depth 5 --ab-depth 6   # what is in results/ (MiniMax depth 5 takes ~12 min)
python3 test_engine.py                        # perft + "Alpha-Beta == MiniMax" + mate tests
```

## Web UI
```bash
cd Detyra3
python3 ui/server.py                          # opens http://localhost:8000
```
- **Analyze:** the board with the assignment position. Choose the side to move, the depth (1–6) and the algorithms, and press **Search**. It shows the best move as an arrow, the score, the nodes, the time, the cut-offs and the PV for every algorithm. Click the PV moves (or use ← →) to step through the line on the board. MiniMax also shows the exact value of **every** root move. Click pieces to play moves, **Play best move** to let the engine move, or paste any FEN.
- **Compare:** the nodes / time chart (log scale) and tables from `results/benchmark.json`, per scenario. **Run live** re-runs depths 1–4 in the browser.

## Files
| File | What it does |
|---|---|
| `chess_engine/board.py` | board, FEN, legal moves, make / unmake, SAN notation, perft |
| `chess_engine/evaluation.py` | the evaluation function (material, PST, king safety, positional terms) |
| `chess_engine/search.py` | MiniMax, Alpha-Beta, move ordering, PV, node counting |
| `minimax_chess.py` | command-line analysis of a position |
| `benchmark.py` | the comparison: writes `results/benchmark.json`, `comparison.md`, `nodes.svg`, `time.svg` |
| `test_engine.py` | perft, Alpha-Beta == MiniMax, mate in 1 |
| `ui/` | web UI (`server.py` + `index.html`) |
