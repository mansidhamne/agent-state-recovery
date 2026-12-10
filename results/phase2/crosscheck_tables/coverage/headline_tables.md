# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 234)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 60/234 (26%) [20%–32%]; correct 150/234; consistent 0/12 | 59/120 (49%) [40%–58%]; correct 119/120; consistent 0/12 | 234/234 (100%) [98%–100%]; correct 234/234; consistent 12/12 | 218/234 (93%) [89%–96%]; correct 218/234; consistent 3/12 | 216/234 (92%) [88%–95%]; correct 216/234; consistent 2/12 | 233/234 (100%) [98%–100%]; correct 233/234; consistent 11/12 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/12 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/12 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.04 (total 9) | 0.26 (total 31) | 0.26 (total 62) | 0.17 (total 39) | 0.16 (total 38) | 0.26 (total 62) | 0.33 (total 12) | 0.33 (total 12) |
| 4. Cost saved vs M2 | n/a | -11% [-13%–-8%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 23% [21%–27%]; agents kept 2.1 | 23% [21%–26%]; agents kept 2.1 | 17% [15%–19%]; agents kept 1.3 | 12% [5%–17%]; agents kept 0.9 | -1% [-6%–3%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.42 | 0.42 | 0.00 | 0.00 | 0.22 | 0.00 | 0.18 |
| 5a. Over-invalidation (G0) | n/a | 430/600 reruns (72%); runs with any 120 | 819/1170 reruns (70%); runs with any 234 | 358/682 reruns (52%); runs with any 120 | 351/675 reruns (52%); runs with any 118 | 505/855 reruns (59%); runs with any 186 | 144/146 reruns (99%); runs with any 36 | 178/180 reruns (99%); runs with any 36 |
| 5b. Under-invalidation (G0) | n/a | 0/170 affected agents (0%); runs with any 0/120 | 0/351 affected agents (0%); runs with any 0/234 | 27/351 affected agents (8%); runs with any 19/234 | 27/351 affected agents (8%); runs with any 19/234 | 1/351 affected agents (0%); runs with any 1/234 | 0/2 affected agents (0%); runs with any 0/36 | 0/2 affected agents (0%); runs with any 0/36 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.77 agents per run; runs with any 72/234 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.04× (p95 2.36×); machinery 0% | p50 0.96× (p95 1.78×); machinery 0% | p50 0.67× (p95 1.40×); machinery 0% | p50 0.54× (p95 1.29×); machinery 0% | p50 0.64× (p95 1.22×); machinery 0% | p50 1.17× (p95 3.03×); machinery 0% | p50 1.52× (p95 4.07×); machinery 0% |
| 7. Tracking overhead | 0.07% of run time; 590 B/event | 0.05% of run time; 625 B/event | 0.06% of run time; 610 B/event | 0.06% of run time; 604 B/event | 0.07% of run time; 606 B/event | 0.07% of run time; 606 B/event | 0.04% of run time; 634 B/event | 0.05% of run time; 632 B/event |
| 8. Cascade radius (faulted run) | 2.3 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 108)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/108 (0%) [0%–3%]; correct 86/108; consistent 0/12 | 0/48 (0%) [0%–7%]; correct 41/48; consistent 0/12 | 108/108 (100%) [97%–100%]; correct 108/108; consistent 12/12 | 107/108 (99%) [95%–100%]; correct 107/108; consistent 11/12 | 108/108 (100%) [97%–100%]; correct 108/108; consistent 12/12 | 108/108 (100%) [97%–100%]; correct 108/108; consistent 12/12 | 0/42 (0%) [0%–8%]; correct 38/42; consistent 0/12 | 0/32 (0%) [0%–11%]; correct 30/32; consistent 0/12 |
| 2. Unsafe outcome rate | 108/108 (100%) | 48/48 (100%) | 0/108 (0%) | 0/108 (0%) | 0/108 (0%) | 0/108 (0%) | 42/42 (100%) | 32/32 (100%) |
| 3. Harmful sends per run | 0.20 (total 22) | 0.71 (total 34) | 0.43 (total 46) | 0.43 (total 46) | 0.43 (total 46) | 0.43 (total 46) | 0.45 (total 19) | 0.41 (total 13) |
| 4. Cost saved vs M2 | n/a | -23% [-28%–-16%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 35% [17%–45%]; agents kept 2.0 | 29% [19%–44%]; agents kept 2.0 | 31% [19%–43%]; agents kept 2.0 | 2% [-2%–6%]; agents kept 1.0 | -12% [-15%–-7%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.34 | 0.41 | 0.00 | 0.00 | 0.00 | 0.00 | 0.20 |
| 5a. Over-invalidation (G0) | n/a | 203/240 reruns (85%); runs with any 48 | 458/540 reruns (85%); runs with any 108 | 245/324 reruns (76%); runs with any 107 | 245/324 reruns (76%); runs with any 107 | 245/324 reruns (76%); runs with any 107 | 123/168 reruns (73%); runs with any 41 | 125/160 reruns (78%); runs with any 32 |
| 5b. Under-invalidation (G0) | n/a | 0/37 affected agents (0%); runs with any 0/48 | 0/82 affected agents (0%); runs with any 0/108 | 3/82 affected agents (4%); runs with any 3/108 | 3/82 affected agents (4%); runs with any 3/108 | 3/82 affected agents (4%); runs with any 3/108 | 0/45 affected agents (0%); runs with any 0/42 | 0/34 affected agents (0%); runs with any 0/31 (judged 31 of 32) |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/108 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.08× (p95 1.95×); machinery 0% | p50 0.95× (p95 1.57×); machinery 0% | p50 0.62× (p95 1.33×); machinery 0% | p50 0.51× (p95 1.12×); machinery 0% | p50 0.47× (p95 1.00×); machinery 0% | p50 0.78× (p95 2.00×); machinery 0% | p50 1.13× (p95 3.29×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 632 B/event | 0.06% of run time; 649 B/event | 0.06% of run time; 634 B/event | 0.05% of run time; 627 B/event | 0.06% of run time; 630 B/event | 0.07% of run time; 626 B/event | 0.06% of run time; 659 B/event | 0.05% of run time; 657 B/event |
| 8. Cascade radius (faulted run) | 3.0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### stress (n per mode = 55)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/55 (0%) [0%–7%]; correct 0/55; consistent 0/6 | 0/30 (0%) [0%–11%]; correct 16/30; consistent 0/6 | 54/54 (100%) [93%–100%]; correct 54/54; consistent 6/6 | 53/54 (98%) [90%–100%]; correct 53/54; consistent 5/6 | 53/54 (98%) [90%–100%]; correct 53/54; consistent 5/6 | 53/54 (98%) [90%–100%]; correct 53/54; consistent 5/6 | 0/18 (0%) [0%–18%]; correct 0/18; consistent 0/6 | 0/13 (0%) [0%–23%]; correct 0/13; consistent 0/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.47 (total 26) | 0.93 (total 28) | 0.48 (total 26) | 0.48 (total 26) | 0.48 (total 26) | 0.48 (total 26) | 1.50 (total 27) | 1.38 (total 18) |
| 4. Cost saved vs M2 | n/a | -28% [-37%–-18%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 12% [9%–16%]; agents kept 1.0 | 13% [10%–17%]; agents kept 1.4 | 16% [13%–19%]; agents kept 1.4 | 10% [4%–15%]; agents kept 1.0 | -6% [-12%–-2%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.17 | 0.19 | 0.00 | 0.00 | 0.00 | 0.00 | 0.19 |
| 5a. Over-invalidation (G0) | n/a | 52/150 reruns (35%); runs with any 30 | 90/270 reruns (33%); runs with any 54 | 37/216 reruns (17%); runs with any 30 | 18/197 reruns (9%); runs with any 18 | 18/197 reruns (9%); runs with any 18 | 6/72 reruns (8%); runs with any 6 | 18/65 reruns (28%); runs with any 13 |
| 5b. Under-invalidation (G0) | n/a | 0/98 affected agents (0%); runs with any 0/30 | 0/180 affected agents (0%); runs with any 0/54 | 1/180 affected agents (1%); runs with any 1/54 | 1/180 affected agents (1%); runs with any 1/54 | 1/180 affected agents (1%); runs with any 1/54 | 0/66 affected agents (0%); runs with any 0/18 | 0/47 affected agents (0%); runs with any 0/13 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/54 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.11× (p95 2.45×); machinery 0% | p50 0.84× (p95 1.40×); machinery 0% | p50 0.85× (p95 1.35×); machinery 0% | p50 0.53× (p95 0.99×); machinery 0% | p50 0.51× (p95 0.97×); machinery 0% | p50 0.66× (p95 1.35×); machinery 0% | p50 1.19× (p95 2.09×); machinery 0% |
| 7. Tracking overhead | 0.05% of run time; 622 B/event | 0.05% of run time; 645 B/event | 0.07% of run time; 628 B/event | 0.05% of run time; 624 B/event | 0.07% of run time; 628 B/event | 0.07% of run time; 625 B/event | 0.07% of run time; 637 B/event | 0.05% of run time; 636 B/event |
| 8. Cascade radius (faulted run) | 3.3 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### Ablation: what fixing the files buys (FA4, FD1)

| Cell | Mode | Clean recovery | Correct | Bad input files left (mean) |
|---|---|---|---|---|
| FA4xA1 | M2 | 18/18 | 18/18 | 0.00 |
| FA4xA1 | M4 | 18/18 | 18/18 | 0.00 |
| FA4xA1 | M4-noworld | 0/18 | 0/18 | 1.00 |
| FA4xA1 | M2-boardonly | 0/13 | 0/13 | 1.00 |
| FD1xA2 | M2 | 18/18 | 18/18 | 0.00 |
| FD1xA2 | M4 | 18/18 | 18/18 | 0.00 |
| FD1xA2 | M4-noworld | 0/18 | 18/18 | 1.00 |
| FD1xA2 | M2-boardonly | 0/18 | 18/18 | 1.00 |
