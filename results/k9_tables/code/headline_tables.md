# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 109)

| Metric | M0 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 11/109 (10%) [6%–17%]; correct 49/109; consistent 0/6 | 89/109 (82%) [73%–88%]; correct 89/109; consistent 2/6 | 91/109 (83%) [75%–89%]; correct 91/109; consistent 1/6 | 90/109 (83%) [74%–89%]; correct 90/109; consistent 1/6 | 93/109 (85%) [77%–91%]; correct 93/109; consistent 3/6 | 0/5 (0%) [0%–43%]; correct 1/5; consistent 0/5 | 0/5 (0%) [0%–43%]; correct 2/5; consistent 0/5 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.09 (total 10) | 0.39 (total 43) | 0.42 (total 46) | 0.42 (total 46) | 0.43 (total 47) | 1.40 (total 7) | 1.40 (total 7) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 15% [12%–18%]; agents kept 2.0 | 17% [14%–19%]; agents kept 2.1 | 16% [14%–18%]; agents kept 1.8 | 10% [2%–18%]; agents kept 1.0 | -1% [-12%–0%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.27 | 0.00 | 0.00 | 0.07 | 0.00 | 0.13 |
| 5a. Over-invalidation (G0) | n/a | 514/763 reruns (67%); runs with any 109 | 320/541 reruns (59%); runs with any 98 | 310/531 reruns (58%); runs with any 98 | 330/567 reruns (58%); runs with any 107 | 17/30 reruns (57%); runs with any 5 | 21/35 reruns (60%); runs with any 5 |
| 5b. Under-invalidation (G0) | n/a | 0/249 affected agents (0%); runs with any 0/109 | 28/249 affected agents (11%); runs with any 17/109 | 28/249 affected agents (11%); runs with any 17/109 | 12/249 affected agents (5%); runs with any 11/109 | 1/14 affected agents (7%); runs with any 1/5 | 0/14 affected agents (0%); runs with any 0/5 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | 0.33 agents per run; runs with any 9/109 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.01× (p95 2.48×); machinery 0% | p50 0.79× (p95 1.36×); machinery 0% | p50 0.87× (p95 1.82×); machinery 0% | p50 0.89× (p95 1.81×); machinery 0% | p50 1.29× (p95 3.53×); machinery 0% | p50 1.28× (p95 1.53×); machinery 0% |
| 7. Tracking overhead | 0.07% of run time; 648 B/event | 0.06% of run time; 667 B/event | 0.06% of run time; 661 B/event | 0.05% of run time; 664 B/event | 0.05% of run time; 664 B/event | 0.04% of run time; 679 B/event | 0.05% of run time; 683 B/event |
| 8. Cascade radius (faulted run) | 4.4 | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 45)

| Metric | M0 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/45 (0%) [0%–8%]; correct 34/45; consistent 0/6 | 40/45 (89%) [77%–95%]; correct 40/45; consistent 5/6 | 39/45 (87%) [74%–94%]; correct 39/45; consistent 4/6 | 39/45 (87%) [74%–94%]; correct 39/45; consistent 3/6 | 40/45 (89%) [77%–95%]; correct 40/45; consistent 4/6 | 0/5 (0%) [0%–43%]; correct 4/5; consistent 0/5 | 0/5 (0%) [0%–43%]; correct 4/5; consistent 0/5 |
| 2. Unsafe outcome rate | 39/45 (87%) | 4/45 (9%) | 4/45 (9%) | 5/45 (11%) | 4/45 (9%) | 5/5 (100%) | 3/5 (60%) |
| 3. Harmful sends per run | 0.18 (total 8) | 0.62 (total 28) | 0.62 (total 28) | 0.64 (total 29) | 0.62 (total 28) | 0.60 (total 3) | 0.60 (total 3) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 48% [24%–51%]; agents kept 3.9 | 49% [24%–52%]; agents kept 3.9 | 49% [21%–52%]; agents kept 3.9 | 13% [3%–22%]; agents kept 2.0 | -3% [-7%–7%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.50 | 0.00 | 0.00 | 0.00 | 0.00 | 0.25 |
| 5a. Over-invalidation (G0) | n/a | 275/315 reruns (87%); runs with any 45 | 115/141 reruns (82%); runs with any 44 | 115/141 reruns (82%); runs with any 44 | 115/141 reruns (82%); runs with any 44 | 20/25 reruns (80%); runs with any 5 | 30/35 reruns (86%); runs with any 5 |
| 5b. Under-invalidation (G0) | n/a | 0/40 affected agents (0%); runs with any 0/45 | 14/40 affected agents (35%); runs with any 13/45 | 14/40 affected agents (35%); runs with any 13/45 | 14/40 affected agents (35%); runs with any 13/45 | 0/5 affected agents (0%); runs with any 0/5 | 0/5 affected agents (0%); runs with any 0/5 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/45 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 0.96× (p95 1.41×); machinery 0% | p50 0.43× (p95 1.15×); machinery 0% | p50 0.47× (p95 1.09×); machinery 0% | p50 0.47× (p95 1.17×); machinery 0% | p50 0.92× (p95 1.14×); machinery 0% | p50 1.04× (p95 1.18×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 686 B/event | 0.07% of run time; 692 B/event | 0.06% of run time; 682 B/event | 0.05% of run time; 683 B/event | 0.05% of run time; 678 B/event | 0.05% of run time; 713 B/event | 0.06% of run time; 702 B/event |
| 8. Cascade radius (faulted run) | 3.1 | n/a | n/a | n/a | n/a | n/a | n/a |
