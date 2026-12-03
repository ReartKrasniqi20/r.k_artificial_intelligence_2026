# Task 2 – Seating the guests (SAT)

## Problem
100 guests have to be seated at **10 tables with 10 chairs** each.
- A list of pairs that **must not** sit at the same table, e.g. `(M1, M5)`.
- A list of pairs that **must** sit at the same table.
- At every table the difference between the number of men and women is at most **±3**.

The task asks for the **SAT formula**. The program also builds the formula for a concrete instance, writes it in DIMACS format, solves it with its own SAT solver and checks the seating.

## 1. Variables
```
x(g,t) = true  ⇔  guest g sits at table t          g = 1..100, t = 1..10
```
That gives **1 000** propositional variables. Each `AtMost` constraint adds counter variables `s(i,j)` (see 3).

Data: `Forbidden` = pairs that can't sit together, `Together` = pairs that must sit together, `M` = men, `W` = women, `C = 10` chairs, `D = 3` allowed difference.

## 2. The SAT formula (CNF)
**(1) Every guest gets a table** (100 clauses):
```
⋀_g ( x(g,1) ∨ x(g,2) ∨ … ∨ x(g,10) )
```
**(2) No guest at two tables** (pairwise, 100 · 45 = 4 500 clauses):
```
⋀_g ⋀_{t<t'} ( ¬x(g,t) ∨ ¬x(g,t') )
```
**(3) At most 10 guests per table**:
```
⋀_t AtMost_10 { x(1,t), …, x(100,t) }
```
There are 100 guests and 100 chairs, so with (1) and (2) every table ends up **exactly** full.

**(4) Forbidden pairs**: for every `(a,b) ∈ Forbidden`:
```
⋀_t ( ¬x(a,t) ∨ ¬x(b,t) )
```
**(5) Together pairs**: for every `(a,b) ∈ Together`, `x(a,t) ↔ x(b,t)`:
```
⋀_t ( ¬x(a,t) ∨ x(b,t) ) ∧ ( x(a,t) ∨ ¬x(b,t) )
```
**(6) Gender balance**: a full table has `m + w = 10`, so
```
|m − w| ≤ 3  ⇔  |2m − 10| ≤ 3  ⇔  4 ≤ m ≤ 6  ⇔  m ≤ 6 ∧ w ≤ 6
⋀_t AtMost_6 { x(g,t) : g ∈ M }  ∧  AtMost_6 { x(g,t) : g ∈ W }
```
(In general `K = ⌊(C + D) / 2⌋`. "At least 4 men" is the same as "at most 6 women", so only *at most* constraints are needed.)

**(7) Symmetry breaking** *(optional)*: all tables are the same, so any solution can be relabeled in 10! ways. `x(1,1)` fixes the first guest to table 1.

The whole formula is `(1) ∧ (2) ∧ (3) ∧ (4) ∧ (5) ∧ (6) ∧ (7)`. A satisfying assignment is a seating: guest `g` sits at the table `t` with `x(g,t) = true`.

## 3. AtMost_k in CNF (sequential counter, Sinz 2005)
Writing `AtMost_k(x₁..xₙ)` naively forbids every subset of `k+1` variables, which is `C(n, k+1)` clauses: `C(100, 11) ≈ 1.4·10¹⁴` for one table. The **sequential counter** adds variables `s(i,j)` = "at least `j` of `x₁..xᵢ` are true" and needs only `O(n·k)` clauses:
```
¬x₁ ∨ s(1,1)                      ¬s(1,j)                  for j = 2..k
¬xᵢ ∨ s(i,1)                      ¬s(i−1,1) ∨ s(i,1)
¬xᵢ ∨ ¬s(i−1,j−1) ∨ s(i,j)        ¬s(i−1,j) ∨ s(i,j)       for j = 2..k
¬xᵢ ∨ ¬s(i−1,k)                   (the (k+1)-th true variable is forbidden)
```

## 4. Size of the formula (default instance, `seed 1`)
| Part | Clauses |
|---|---|
| (1) every guest at a table | 100 |
| (2) at most one table per guest | 4 500 |
| (3) at most 10 guests per table | 20 690 |
| (4) 250 forbidden pairs | 2 500 |
| (5) 30 together pairs | 600 |
| (6) at most 6 men / 6 women per table | 12 620 |
| (7) symmetry | 1 |
| **total** | **41 011 clauses, 16 780 variables** (1 000 `x` + 15 780 counter) |

**Landscape:** `2^1000` truth assignments of the `x` variables, or `10^100` ways to give each guest one table. Even after (1)+(2) it's far beyond enumeration.

**Objective function** (used to check a seating):
`f = #guests without a table + #seats over capacity + #forbidden pairs together + #together pairs apart + #unbalanced tables`. `f = 0` ⇔ every condition holds.

## 5. Solving: CDCL
The formula is solved by a small **CDCL** solver (Conflict-Driven Clause Learning, the method used by modern SAT solvers) written from scratch:
- **unit propagation** with two watched literals per clause,
- **conflict analysis** with the first-UIP scheme, which learns a new clause and **backjumps**,
- **VSIDS-style activities** (variables in recent conflicts are decided first) and saved phases,
- **restarts** on the Luby sequence.

It is a complete method: it either returns a model or proves that none exists (UNSAT). It was tested against brute force on 400 random small formulas: 0 mismatches.

### Results
| Instance | Result | Time | Decisions | Conflicts |
|---|---|---|---|---|
| seed 1, 250 forbidden, 30 together | SAT, f = 0 | 0.8 s | 1 192 | 2 |
| seed 3, 600 forbidden | SAT, f = 0 | 0.8 s | 1 110 | 5 |
| seed 4, 900 forbidden, 60 together | SAT, f = 0 | 0.6 s | 782 | 63 |
| `--unsat`: A–B and B–C together, A–C forbidden | **UNSAT** | 0.1 s | 45 | 18 |

The instances are generated around a hidden valid seating, so a solution is known to exist. `--unsat` adds a contradiction (A with B, B with C, but A not with C), and the solver proves that no seating exists. The DIMACS file (`--cnf`) can also be given to any other SAT solver (MiniSat, Glucose, Kissat).

## How to run
```bash
python3 sat_seating.py                            # default instance
python3 sat_seating.py --seed 4 --forbidden 900 --together 60
python3 sat_seating.py --unsat                    # contradictory lists -> UNSAT
python3 sat_seating.py --cnf seating.cnf          # also write the formula in DIMACS
```
