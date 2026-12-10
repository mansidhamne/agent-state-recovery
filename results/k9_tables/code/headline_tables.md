# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 216)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 22/216 (10%) [7%–15%]; correct 94/216; consistent 0/6 | 35/109 (32%) [24%–41%]; correct 94/109; consistent 0/6 | 186/216 (86%) [81%–90%]; correct 186/216; consistent 2/6 | 177/216 (82%) [76%–87%]; correct 177/216; consistent 0/6 | 177/216 (82%) [76%–87%]; correct 177/216; consistent 0/6 | 186/216 (86%) [81%–90%]; correct 186/216; consistent 2/6 | 0/10 (0%) [0%–28%]; correct 3/10; consistent 0/5 | 0/9 (0%) [0%–30%]; correct 3/9; consistent 0/5 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.08 (total 18) | 0.48 (total 52) | 0.40 (total 86) | 0.41 (total 89) | 0.40 (total 87) | 0.42 (total 91) | 1.30 (total 13) | 1.56 (total 14) |
| 4. Cost saved vs M2 | n/a | -5% [-8%–-3%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 15% [13%–17%]; agents kept 2.0 | 17% [15%–19%]; agents kept 2.1 | 16% [15%–18%]; agents kept 1.7 | 9% [5%–14%]; agents kept 1.0 | -1% [-11%–-0%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.27 | 0.27 | 0.00 | 0.00 | 0.07 | 0.00 | 0.12 |
| 5a. Over-invalidation (G0) | n/a | 532/763 reruns (70%); runs with any 109 | 1045/1512 reruns (69%); runs with any 216 | 652/1081 reruns (60%); runs with any 194 | 634/1063 reruns (60%); runs with any 194 | 673/1135 reruns (59%); runs with any 212 | 36/60 reruns (60%); runs with any 10 | 39/63 reruns (62%); runs with any 9 |
| 5b. Under-invalidation (G0) | n/a | 0/231 affected agents (0%); runs with any 0/109 | 0/467 affected agents (0%); runs with any 0/216 | 38/467 affected agents (8%); runs with any 19/216 | 38/467 affected agents (8%); runs with any 19/216 | 5/467 affected agents (1%); runs with any 5/216 | 1/25 affected agents (4%); runs with any 1/10 | 0/24 affected agents (0%); runs with any 0/9 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.33 agents per run; runs with any 18/216 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.91× (p95 28.13×); machinery 0% | p50 1.00× (p95 1.78×); machinery 0% | p50 0.81× (p95 1.35×); machinery 0% | p50 0.87× (p95 1.60×); machinery 0% | p50 0.89× (p95 1.70×); machinery 0% | p50 1.90× (p95 14.53×); machinery 0% | p50 1.34× (p95 8.52×); machinery 0% |
| 7. Tracking overhead | 0.05% of run time; 646 B/event | 0.03% of run time; 684 B/event | 0.05% of run time; 668 B/event | 0.05% of run time; 660 B/event | 0.04% of run time; 663 B/event | 0.05% of run time; 663 B/event | 0.02% of run time; 676 B/event | 0.04% of run time; 688 B/event |
| 8. Cascade radius (faulted run) | 4.4 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 90)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/90 (0%) [0%–4%]; correct 63/90; consistent 0/6 | 0/45 (0%) [0%–8%]; correct 41/45; consistent 0/6 | 76/90 (84%) [76%–91%]; correct 76/90; consistent 4/6 | 76/90 (84%) [76%–91%]; correct 76/90; consistent 4/6 | 75/90 (83%) [74%–90%]; correct 75/90; consistent 3/6 | 78/90 (87%) [78%–92%]; correct 78/90; consistent 4/6 | 0/11 (0%) [0%–26%]; correct 10/11; consistent 0/5 | 0/7 (0%) [0%–35%]; correct 6/7; consistent 0/5 |
| 2. Unsafe outcome rate | 78/90 (87%) | 40/45 (89%) | 9/90 (10%) | 9/90 (10%) | 10/90 (11%) | 9/90 (10%) | 11/11 (100%) | 5/7 (71%) |
| 3. Harmful sends per run | 0.20 (total 18) | 0.82 (total 37) | 0.62 (total 56) | 0.63 (total 57) | 0.64 (total 58) | 0.63 (total 57) | 0.55 (total 6) | 0.57 (total 4) |
| 4. Cost saved vs M2 | n/a | -6% [-9%–-3%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 48% [35%–50%]; agents kept 3.8 | 48% [41%–50%]; agents kept 3.8 | 48% [34%–51%]; agents kept 3.8 | 13% [2%–21%]; agents kept 2.0 | -3% [-7%–-1%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.48 | 0.49 | 0.00 | 0.00 | 0.00 | 0.00 | 0.25 |
| 5a. Over-invalidation (G0) | n/a | 289/315 reruns (92%); runs with any 45 | 569/630 reruns (90%); runs with any 90 | 230/288 reruns (80%); runs with any 87 | 230/288 reruns (80%); runs with any 87 | 230/288 reruns (80%); runs with any 87 | 44/55 reruns (80%); runs with any 11 | 42/49 reruns (86%); runs with any 7 |
| 5b. Under-invalidation (G0) | n/a | 0/26 affected agents (0%); runs with any 0/45 | 0/61 affected agents (0%); runs with any 0/90 | 3/61 affected agents (5%); runs with any 3/90 | 3/61 affected agents (5%); runs with any 3/90 | 3/61 affected agents (5%); runs with any 3/90 | 0/11 affected agents (0%); runs with any 0/11 | 0/7 affected agents (0%); runs with any 0/7 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/90 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.57× (p95 11.14×); machinery 0% | p50 0.97× (p95 1.42×); machinery 0% | p50 0.46× (p95 1.13×); machinery 0% | p50 0.46× (p95 1.14×); machinery 0% | p50 0.47× (p95 1.28×); machinery 0% | p50 1.50× (p95 33.10×); machinery 0% | p50 1.15× (p95 27.21×); machinery 0% |
| 7. Tracking overhead | 0.05% of run time; 688 B/event | 0.03% of run time; 706 B/event | 0.05% of run time; 690 B/event | 0.05% of run time; 684 B/event | 0.04% of run time; 686 B/event | 0.05% of run time; 680 B/event | 0.03% of run time; 711 B/event | 0.04% of run time; 691 B/event |
| 8. Cascade radius (faulted run) | 3.2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
