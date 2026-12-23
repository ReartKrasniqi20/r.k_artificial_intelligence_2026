# Task 1 – Social Golfers Problem (DFS + Backtracking)

## Problem
32 golfers play golf once a week, always in groups of 4. **For how many weeks can they play so that no two golfers play in the same group more than once?**

In general: can `n = g × s` golfers be scheduled in `g` groups of `s` players for `w` weeks so that no two golfers share a group more than once? The assignment's question is the instance `g = 8, s = 4`.

## Answer (32 golfers, groups of 4)
- **Upper bound: 10 weeks.** Each week a golfer meets 3 new players and there are only 31 others, so `w ≤ 31 / 3`, which rounds down to 10.
- **DFS with backtracking finds a schedule for 7 weeks** in about 0.6 s (`python3 social_golfers.py 8 4 --max`). For 8 weeks it doesn't find one within the time limit.
- The known optimum is **10 weeks**. It was first found in 2004 with a mathematical construction, not by uninformed search. 8 and 9 weeks need much stronger symmetry breaking or local search.

```
week  1: { 0  1  2  3}  { 4  5  6  7}  { 8  9 10 11}  {12 13 14 15}  {16 17 18 19}  {20 21 22 23}  {24 25 26 27}  {28 29 30 31}
week  2: { 0  4  8 12}  { 1 16 20 24}  { 2  5  9 28}  { 3 13 17 21}  { 6 10 25 29}  { 7 14 18 22}  {11 15 26 30}  {19 23 27 31}
week  3: { 0  5 10 13}  { 1 18 23 26}  { 2  4 11 29}  { 3 14 16 27}  { 6 21 24 28}  { 7  8 15 19}  { 9 20 25 30}  {12 17 22 31}
week  4: { 0  6  9 14}  { 1 17 27 29}  { 2 15 20 31}  { 3  7 26 28}  { 4 10 18 21}  { 5  8 16 22}  {11 12 19 25}  {13 23 24 30}
week  5: { 0  7 11 16}  { 1 21 25 31}  { 2 13 18 27}  { 3  6  8 30}  { 4  9 22 24}  { 5 15 17 23}  {10 12 20 28}  {14 19 26 29}
week  6: { 0 15 18 24}  { 1  5 11 14}  { 2  6 17 26}  { 3  4 19 20}  { 7  9 13 31}  { 8 23 25 28}  {10 22 27 30}  {12 16 21 29}
week  7: { 0 19 22 28}  { 1  7 12 30}  { 2 10 16 23}  { 3  5 24 29}  { 4 14 17 25}  { 6 11 18 31}  { 8 13 20 26}  { 9 15 21 27}
objective f = 0
```

A smaller example, `3-3-4` (9 golfers):
```
week 1: {0 1 2}  {3 4 5}  {6 7 8}
week 2: {0 3 6}  {1 4 7}  {2 5 8}
week 3: {0 4 8}  {1 5 6}  {2 3 7}
week 4: {0 5 7}  {1 3 8}  {2 4 6}
```

## 1. Model
A **constraint satisfaction problem** solved as a search problem:

| Part | Definition |
|---|---|
| **State** | A partially filled schedule |
| **Initial state** | Week 1 fixed as `{0..s-1}, {s..2s-1}, …`, every other week empty |
| **Action** | Put a golfer into the next free slot (week by week, group by group, position by position) |
| **Goal test** | All `w × g × s` slots filled. Every action respects the rules, so a full schedule is valid |
| **Path cost** | 1 per placed golfer. Every solution lies at depth `(w − 1) · n` |

## 2. Representation
- **Variables:** `x(t, k, p)` = the golfer in week `t`, group `k`, position `p`.
- **Domain:** `{0, …, n − 1}`.
- **Constraints (hard):**
  - each golfer plays exactly once per week (all slots of a week are different)
  - **socialisation:** any two golfers share a group in at most one week
- **Symmetry breaking** (removes schedules that are only renamings of another one):
  - week 1 is fixed
  - players in a group are in increasing order
  - groups in a week are ordered by their first player (so a group always starts with the smallest golfer not yet placed that week)
  - weeks are ordered by who plays with golfer 0
- **In the code:** `schedule[week][group]` is a list of golfers, `met[p]` is a bitmask of the golfers `p` has already played with, so "has `p` met anyone in this group?" is a single `&`.
- **Value ordering (fail-first):** in each slot, the golfer with the fewest possible partners left that week is tried first. This took 32 golfers from 5 weeks to 7.
- **Forward check:** at the start of each group, every golfer still free that week must have at least `s − 1` free golfers he hasn't met yet. Otherwise the week can't be finished, and we backtrack early.

## 3. Objective function
Count the repeated meetings:

```
f(schedule) = Σ over pairs of golfers max(0, times they share a group − 1)
```

`f = 0` exactly when the schedule is valid, so the goal is to **minimize f to 0**. The program prints `f` for the schedule it finds.

## 4. Landscape (search space size)
One week can be split into groups in `P = n! / ((s!)^g · g!)` ways.

| Instance | Golfers | `P` per week | All schedules `P^w` | With week 1 fixed `P^(w−1)` |
|---|---|---|---|---|
| 3-3-4 | 9 | 280 | 6.1·10⁹ | 2.2·10⁷ |
| 4-4-5 | 16 | 2 627 625 | 1.3·10³² | 4.8·10²⁵ |
| 5-3-7 (Kirkman) | 15 | 1 401 400 | 1.1·10⁴³ | 7.6·10³⁶ |

**Upper bound on weeks:** each week a golfer meets `s − 1` new players and there are only `n − 1` others, so `w ≤ (n − 1)/(s − 1)`. The program refuses instances above this bound straight away (e.g. 3-3-5).

## 5. Algorithm: DFS with backtracking
- Fill the slots in order. For each slot try the legal golfers in increasing order.
- A golfer is legal if he isn't already playing that week, isn't smaller than the previous player in the group, and hasn't met anyone already in the group.
- If a slot has no legal golfer, **backtrack**: undo the last placement and try the next golfer there.
- Memory `O(depth)`, since only the current schedule is kept.

### Results (`python3 social_golfers.py g s w`)
| Instance | Result | Nodes generated | Time |
|---|---|---|---|
| 3-3-4 | solved | 28 | instant |
| 4-4-5 | solved | 64 | instant |
| 8-4-6 (32 golfers) | solved | 299 | instant |
| **8-4-7 (32 golfers)** | **solved** | 191 134 | ~0.6 s |
| 8-4-8 (32 golfers) | not found within 60 s | > 25 000 000 | – |
| 5-3-6 | solved | 149 450 | ~0.3 s |
| 5-4-5 | solved | 73 100 | ~0.2 s |
| 4-3-5 | **no solution** (search exhausted) | 1 636 921 | ~4 s |
| 5-3-7 (Kirkman's schoolgirls) | solved | 18 095 663 | ~40 s |

**What this shows:**
- For up to 6 weeks of the 32 golfers the first golfer tried almost always works, so DFS walks nearly straight down the tree. Each extra week leaves fewer unused pairs: 7 weeks needs 191 134 nodes, and 8 weeks doesn't finish. The tree grows exponentially as the problem gets tighter.
- Kirkman's problem (15 schoolgirls walking in threes for 7 days) uses *every* possible pair exactly once, so there is no slack at all. DFS has to backtrack millions of times.
- 4-3-5 has no solution. DFS proves it only by exploring the whole (symmetry-reduced) tree.

## How to run
```bash
python3 social_golfers.py 8 4 --max      # the assignment: most weeks for 32 golfers
python3 social_golfers.py 8 4 7
python3 social_golfers.py 3 3 4
python3 social_golfers.py 5 3 7          # Kirkman's schoolgirl problem, ~40 s
```
