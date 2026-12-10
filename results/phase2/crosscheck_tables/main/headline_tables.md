# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 90)

| Metric | M0 | M1 | M2 | M3 | M4 | M4-window | M4-rc |
|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 6/90 (7%) [3%–14%]; correct 20/90; consistent 0/6 | 54/90 (60%) [50%–70%]; correct 90/90; consistent 0/6 | 89/90 (99%) [94%–100%]; correct 89/90; consistent 5/6 | 3/90 (3%) [1%–9%]; correct 20/90; consistent 0/6 | 89/90 (99%) [94%–100%]; correct 89/90; consistent 5/6 | 90/90 (100%) [96%–100%]; correct 90/90; consistent 6/6 | 90/90 (100%) [96%–100%]; correct 90/90; consistent 6/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.08 (total 7) | 0.14 (total 13) | 0.16 (total 14) | 0.07 (total 6) | 0.16 (total 14) | 0.16 (total 14) | 0.16 (total 14) |
| 4. Cost saved vs M2 | n/a | -11% [-15%–-6%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a | 11% [4%–13%]; agents kept 1.1 | 8% [1%–12%]; agents kept 1.2 | 8% [2%–11%]; agents kept 1.2 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.21 | 0.22 | n/a | 0.00 | 0.00 | 0.00 |
| 5a. Over-invalidation (G0) | n/a | 191/450 reruns (42%); runs with any 90 | 191/450 reruns (42%); runs with any 90 | n/a | 88/347 reruns (25%); runs with any 38 | 87/346 reruns (25%); runs with any 37 | 87/346 reruns (25%); runs with any 37 |
| 5b. Under-invalidation (G0) | n/a | 0/259 affected agents (0%); runs with any 0/90 | 0/259 affected agents (0%); runs with any 0/90 | n/a | 0/259 affected agents (0%); runs with any 0/90 | 0/259 affected agents (0%); runs with any 0/90 | 0/259 affected agents (0%); runs with any 0/90 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/90 |
| 6. Relative recovery time | n/a | p50 1.01× (p95 1.54×); machinery n/a | p50 0.90× (p95 1.51×); machinery n/a | n/a | p50 0.88× (p95 1.37×); machinery 0% | p50 1.17× (p95 1.87×); machinery 0% | p50 1.46× (p95 2.77×); machinery 0% |
| 7. Tracking overhead | 0.10% of run time; 553 B/event | n/a | n/a | 0.09% of run time; 555 B/event | 0.12% of run time; 582 B/event | 0.09% of run time; 586 B/event | 0.07% of run time; 585 B/event |
| 8. Cascade radius (faulted run) | 3.1 | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 36)

| Metric | M0 | M1 | M2 | M3 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/36 (0%) [0%–10%]; correct 35/36; consistent 0/6 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/6 | 35/36 (97%) [86%–100%]; correct 35/36; consistent 5/6 | 35/36 (97%) [86%–100%]; correct 35/36; consistent 5/6 | 35/36 (97%) [86%–100%]; correct 35/36; consistent 5/6 | 0/18 (0%) [0%–18%]; correct 18/18; consistent 0/6 | 0/18 (0%) [0%–18%]; correct 18/18; consistent 0/6 |
| 2. Unsafe outcome rate | 36/36 (100%) | 36/36 (100%) | 0/36 (0%) | 36/36 (100%) | 0/36 (0%) | 0/36 (0%) | 0/36 (0%) | 18/18 (100%) | 18/18 (100%) |
| 3. Harmful sends per run | 0.00 (total 0) | 0.33 (total 12) | 0.33 (total 12) | 0.00 (total 0) | 0.33 (total 12) | 0.33 (total 12) | 0.31 (total 11) | 0.33 (total 6) | 0.33 (total 6) |
| 4. Cost saved vs M2 | n/a | -21% [-24%–-15%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a | 22% [8%–37%]; agents kept 2.0 | 25% [6%–38%]; agents kept 2.0 | 25% [9%–38%]; agents kept 2.0 | -13% [-19%–-7%]; agents kept 1.0 | -32% [-34%–-28%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.37 | 0.40 | n/a | 0.00 | 0.00 | 0.00 | 0.00 | 0.20 |
| 5a. Over-invalidation (G0) | n/a | 160/180 reruns (89%); runs with any 36 | 160/180 reruns (89%); runs with any 36 | n/a | 88/108 reruns (81%); runs with any 36 | 88/108 reruns (81%); runs with any 36 | 88/108 reruns (81%); runs with any 36 | 52/72 reruns (72%); runs with any 18 | 70/90 reruns (78%); runs with any 18 |
| 5b. Under-invalidation (G0) | n/a | 0/20 affected agents (0%); runs with any 0/36 | 0/20 affected agents (0%); runs with any 0/36 | n/a | 0/20 affected agents (0%); runs with any 0/36 | 0/20 affected agents (0%); runs with any 0/36 | 0/20 affected agents (0%); runs with any 0/36 | 0/20 affected agents (0%); runs with any 0/18 | 0/20 affected agents (0%); runs with any 0/18 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/36 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 0.98× (p95 1.41×); machinery n/a | p50 0.79× (p95 1.07×); machinery n/a | n/a | p50 0.59× (p95 1.32×); machinery 0% | p50 0.86× (p95 1.50×); machinery 0% | p50 1.04× (p95 1.77×); machinery 0% | p50 0.88× (p95 1.44×); machinery 0% | p50 1.36× (p95 1.68×); machinery 0% |
| 7. Tracking overhead | 0.08% of run time; 639 B/event | n/a | n/a | 0.08% of run time; 641 B/event | 0.12% of run time; 630 B/event | 0.10% of run time; 634 B/event | 0.07% of run time; 630 B/event | 0.10% of run time; 661 B/event | 0.08% of run time; 661 B/event |
| 8. Cascade radius (faulted run) | 3.0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### stress (n per mode = 54)

| Metric | M0 | M1 | M2 | M3 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/54 (0%) [0%–7%]; correct 0/54; consistent 0/6 | 0/54 (0%) [0%–7%]; correct 31/54; consistent 0/6 | 54/54 (100%) [93%–100%]; correct 54/54; consistent 6/6 | 11/54 (20%) [12%–33%]; correct 11/54; consistent 0/6 | 53/54 (98%) [90%–100%]; correct 53/54; consistent 5/6 | 53/54 (98%) [90%–100%]; correct 53/54; consistent 5/6 | 52/54 (96%) [87%–99%]; correct 52/54; consistent 5/6 | 0/18 (0%) [0%–18%]; correct 0/18; consistent 0/6 | 0/18 (0%) [0%–18%]; correct 0/18; consistent 0/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.33 (total 18) | 0.59 (total 32) | 0.33 (total 18) | 0.31 (total 17) | 0.33 (total 18) | 0.33 (total 18) | 0.33 (total 18) | 1.00 (total 18) | 1.00 (total 18) |
| 4. Cost saved vs M2 | n/a | -21% [-31%–-15%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a | 6% [4%–8%]; agents kept 0.9 | 10% [7%–13%]; agents kept 1.3 | 12% [8%–15%]; agents kept 1.3 | 4% [-4%–5%]; agents kept 1.0 | -6% [-9%–-1%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.17 | 0.18 | n/a | 0.00 | 0.00 | 0.00 | 0.00 | 0.19 |
| 5a. Over-invalidation (G0) | n/a | 71/270 reruns (26%); runs with any 54 | 71/270 reruns (26%); runs with any 54 | n/a | 20/219 reruns (9%); runs with any 19 | 0/198 reruns (0%); runs with any 0 | 0/198 reruns (0%); runs with any 0 | 0/72 reruns (0%); runs with any 0 | 18/90 reruns (20%); runs with any 18 |
| 5b. Under-invalidation (G0) | n/a | 0/199 affected agents (0%); runs with any 0/54 | 0/199 affected agents (0%); runs with any 0/54 | n/a | 0/199 affected agents (0%); runs with any 0/54 | 0/199 affected agents (0%); runs with any 0/54 | 0/199 affected agents (0%); runs with any 0/54 | 0/72 affected agents (0%); runs with any 0/18 | 0/72 affected agents (0%); runs with any 0/18 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/54 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.16× (p95 1.92×); machinery n/a | p50 0.84× (p95 1.14×); machinery n/a | n/a | p50 0.92× (p95 1.31×); machinery 0% | p50 0.79× (p95 1.40×); machinery 0% | p50 1.42× (p95 2.99×); machinery 0% | p50 0.98× (p95 1.39×); machinery 0% | p50 1.40× (p95 1.87×); machinery 0% |
| 7. Tracking overhead | 0.09% of run time; 622 B/event | n/a | n/a | 0.08% of run time; 627 B/event | 0.12% of run time; 623 B/event | 0.13% of run time; 626 B/event | 0.07% of run time; 623 B/event | 0.11% of run time; 630 B/event | 0.09% of run time; 629 B/event |
| 8. Cascade radius (faulted run) | 3.4 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### Ablation: what fixing the files buys (FA4, FD1)

| Cell | Mode | Clean recovery | Correct | Bad input files left (mean) |
|---|---|---|---|---|
| FA4xA1 | M2 | 18/18 | 18/18 | 0.00 |
| FA4xA1 | M4 | 18/18 | 18/18 | 0.00 |
| FA4xA1 | M4-noworld | 0/18 | 0/18 | 1.00 |
| FA4xA1 | M2-boardonly | 0/18 | 0/18 | 1.00 |
| FD1xA2 | M2 | 18/18 | 18/18 | 0.00 |
| FD1xA2 | M4 | 18/18 | 18/18 | 0.00 |
| FD1xA2 | M4-noworld | 0/18 | 18/18 | 1.00 |
| FD1xA2 | M2-boardonly | 0/18 | 18/18 | 1.00 |
