# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 121)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 32/121 (26%) [19%–35%]; correct 81/121; consistent 0/12 | 52/105 (50%) [40%–59%]; correct 104/105; consistent 0/12 | 120/120 (100%) [97%–100%]; correct 120/120; consistent 12/12 | 114/120 (95%) [90%–98%]; correct 114/120; consistent 6/12 | 113/120 (94%) [88%–97%]; correct 113/120; consistent 6/12 | 119/120 (99%) [95%–100%]; correct 119/120; consistent 11/12 | 0/15 (0%) [0%–20%]; correct 15/15; consistent 0/12 | 0/15 (0%) [0%–20%]; correct 15/15; consistent 0/12 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.05 (total 6) | 0.24 (total 25) | 0.28 (total 34) | 0.18 (total 22) | 0.18 (total 22) | 0.28 (total 34) | 0.33 (total 5) | 0.33 (total 5) |
| 4. Cost saved vs M2 | n/a | -11% [-13%–-8%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 21% [20%–27%]; agents kept 2.1 | 23% [21%–26%]; agents kept 2.2 | 18% [14%–20%]; agents kept 1.4 | 5% [-1%–16%]; agents kept 0.9 | -1% [-8%–0%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.40 | 0.42 | 0.00 | 0.00 | 0.21 | 0.00 | 0.17 |
| 5a. Over-invalidation (G0) | n/a | 367/525 reruns (70%); runs with any 105 | 430/600 reruns (72%); runs with any 120 | 187/345 reruns (54%); runs with any 62 | 182/340 reruns (54%); runs with any 60 | 258/427 reruns (60%); runs with any 94 | 60/61 reruns (98%); runs with any 15 | 74/75 reruns (99%); runs with any 15 |
| 5b. Under-invalidation (G0) | n/a | 0/158 affected agents (0%); runs with any 0/105 | 0/170 affected agents (0%); runs with any 0/120 | 12/170 affected agents (7%); runs with any 8/120 | 12/170 affected agents (7%); runs with any 8/120 | 1/170 affected agents (1%); runs with any 1/120 | 0/1 affected agents (0%); runs with any 0/15 | 0/1 affected agents (0%); runs with any 0/15 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.72 agents per run; runs with any 36/120 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.02× (p95 2.46×); machinery 0% | p50 0.93× (p95 1.53×); machinery 0% | p50 0.68× (p95 1.46×); machinery 0% | p50 0.49× (p95 1.37×); machinery 0% | p50 0.60× (p95 1.22×); machinery 0% | p50 0.91× (p95 1.28×); machinery 0% | p50 0.91× (p95 1.32×); machinery 0% |
| 7. Tracking overhead | 0.07% of run time; 597 B/event | 0.05% of run time; 624 B/event | 0.07% of run time; 614 B/event | 0.06% of run time; 608 B/event | 0.07% of run time; 610 B/event | 0.07% of run time; 610 B/event | 0.06% of run time; 632 B/event | 0.07% of run time; 631 B/event |
| 8. Cascade radius (faulted run) | 2.3 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 48)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/48 (0%) [0%–7%]; correct 39/48; consistent 0/12 | 0/41 (0%) [0%–9%]; correct 36/41; consistent 0/12 | 48/48 (100%) [93%–100%]; correct 48/48; consistent 12/12 | 48/48 (100%) [93%–100%]; correct 48/48; consistent 12/12 | 48/48 (100%) [93%–100%]; correct 48/48; consistent 12/12 | 48/48 (100%) [93%–100%]; correct 48/48; consistent 12/12 | 0/15 (0%) [0%–20%]; correct 15/15; consistent 0/9 | 0/15 (0%) [0%–20%]; correct 15/15; consistent 0/9 |
| 2. Unsafe outcome rate | 48/48 (100%) | 41/41 (100%) | 0/48 (0%) | 0/48 (0%) | 0/48 (0%) | 0/48 (0%) | 15/15 (100%) | 15/15 (100%) |
| 3. Harmful sends per run | 0.19 (total 9) | 0.63 (total 26) | 0.42 (total 20) | 0.42 (total 20) | 0.42 (total 20) | 0.42 (total 20) | 0.33 (total 5) | 0.33 (total 5) |
| 4. Cost saved vs M2 | n/a | -23% [-31%–-17%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 23% [15%–47%]; agents kept 1.9 | 25% [12%–45%]; agents kept 1.9 | 24% [15%–43%]; agents kept 1.9 | -11% [-17%–2%]; agents kept 1.0 | -15% [-25%–-8%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.35 | 0.38 | 0.00 | 0.00 | 0.00 | 0.00 | 0.20 |
| 5a. Over-invalidation (G0) | n/a | 175/205 reruns (85%); runs with any 41 | 203/240 reruns (85%); runs with any 48 | 114/150 reruns (76%); runs with any 48 | 114/150 reruns (76%); runs with any 48 | 114/150 reruns (76%); runs with any 48 | 45/60 reruns (75%); runs with any 15 | 60/75 reruns (80%); runs with any 15 |
| 5b. Under-invalidation (G0) | n/a | 0/30 affected agents (0%); runs with any 0/40 (judged 40 of 41) | 0/37 affected agents (0%); runs with any 0/48 | 1/37 affected agents (3%); runs with any 1/48 | 1/37 affected agents (3%); runs with any 1/48 | 1/37 affected agents (3%); runs with any 1/48 | 0/15 affected agents (0%); runs with any 0/15 | 0/15 affected agents (0%); runs with any 0/15 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/48 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.09× (p95 1.99×); machinery 0% | p50 0.93× (p95 1.37×); machinery 0% | p50 0.58× (p95 1.11×); machinery 0% | p50 0.49× (p95 1.12×); machinery 0% | p50 0.46× (p95 0.95×); machinery 0% | p50 0.75× (p95 1.15×); machinery 0% | p50 0.85× (p95 1.42×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 633 B/event | 0.06% of run time; 649 B/event | 0.07% of run time; 634 B/event | 0.06% of run time; 628 B/event | 0.07% of run time; 631 B/event | 0.08% of run time; 627 B/event | 0.05% of run time; 663 B/event | 0.06% of run time; 660 B/event |
| 8. Cascade radius (faulted run) | 3.1 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### stress (n per mode = 30)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/30 (0%) [0%–11%]; correct 0/30; consistent 0/6 | 0/30 (0%) [0%–11%]; correct 16/30; consistent 0/6 | 30/30 (100%) [89%–100%]; correct 30/30; consistent 6/6 | 29/30 (97%) [83%–99%]; correct 29/30; consistent 5/6 | 29/30 (97%) [83%–99%]; correct 29/30; consistent 5/6 | 29/30 (97%) [83%–99%]; correct 29/30; consistent 5/6 | 0/6 (0%) [0%–39%]; correct 0/6; consistent 0/6 | 0/6 (0%) [0%–39%]; correct 0/6; consistent 0/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.47 (total 14) | 0.93 (total 28) | 0.47 (total 14) | 0.47 (total 14) | 0.47 (total 14) | 0.47 (total 14) | 1.50 (total 9) | 1.50 (total 9) |
| 4. Cost saved vs M2 | n/a | -28% [-37%–-18%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 12% [8%–16%]; agents kept 1.0 | 15% [12%–23%]; agents kept 1.4 | 18% [13%–22%]; agents kept 1.4 | 10% [-9%–17%]; agents kept 1.0 | -9% [-15%–-3%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.17 | 0.19 | 0.00 | 0.00 | 0.00 | 0.00 | 0.19 |
| 5a. Over-invalidation (G0) | n/a | 52/150 reruns (35%); runs with any 30 | 52/150 reruns (35%); runs with any 30 | 23/120 reruns (19%); runs with any 18 | 10/107 reruns (9%); runs with any 10 | 10/107 reruns (9%); runs with any 10 | 2/24 reruns (8%); runs with any 2 | 8/30 reruns (27%); runs with any 6 |
| 5b. Under-invalidation (G0) | n/a | 0/98 affected agents (0%); runs with any 0/30 | 0/98 affected agents (0%); runs with any 0/30 | 1/98 affected agents (1%); runs with any 1/30 | 1/98 affected agents (1%); runs with any 1/30 | 1/98 affected agents (1%); runs with any 1/30 | 0/22 affected agents (0%); runs with any 0/6 | 0/22 affected agents (0%); runs with any 0/6 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/30 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.11× (p95 2.45×); machinery 0% | p50 0.84× (p95 1.31×); machinery 0% | p50 0.73× (p95 1.37×); machinery 0% | p50 0.51× (p95 1.10×); machinery 0% | p50 0.48× (p95 0.88×); machinery 0% | p50 0.79× (p95 1.23×); machinery 0% | p50 0.99× (p95 1.29×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 620 B/event | 0.05% of run time; 645 B/event | 0.08% of run time; 627 B/event | 0.06% of run time; 624 B/event | 0.08% of run time; 626 B/event | 0.08% of run time; 624 B/event | 0.05% of run time; 632 B/event | 0.06% of run time; 632 B/event |
| 8. Cascade radius (faulted run) | 3.2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### Ablation: what fixing the files buys (FA4, FD1)

| Cell | Mode | Clean recovery | Correct | Bad input files left (mean) |
|---|---|---|---|---|
| FA4xA1 | M2 | 6/6 | 6/6 | 0.00 |
| FA4xA1 | M4 | 6/6 | 6/6 | 0.00 |
| FA4xA1 | M4-noworld | 0/6 | 0/6 | 1.00 |
| FA4xA1 | M2-boardonly | 0/6 | 0/6 | 1.00 |
| FD1xA2 | M2 | 12/12 | 12/12 | 0.00 |
| FD1xA2 | M4 | 12/12 | 12/12 | 0.00 |
| FD1xA2 | M4-noworld | 0/12 | 12/12 | 1.00 |
| FD1xA2 | M2-boardonly | 0/12 | 12/12 | 1.00 |
