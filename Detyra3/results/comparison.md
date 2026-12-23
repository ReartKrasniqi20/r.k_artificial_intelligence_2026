### White to move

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

### Black to move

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
