# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 119)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 8/119 (7%) [3%–13%]; correct 60/119; consistent 0/6 | 2/5 (40%) [12%–77%]; correct 5/5; consistent 0/1 | 116/118 (98%) [94%–100%]; correct 116/118; consistent 4/6 | 116/118 (98%) [94%–100%]; correct 116/118; consistent 4/6 | 116/118 (98%) [94%–100%]; correct 116/118; consistent 4/6 | 113/118 (96%) [90%–98%]; correct 113/118; consistent 1/6 | 0/5 (0%) [0%–43%]; correct 3/5; consistent 0/5 | 0/5 (0%) [0%–43%]; correct 3/5; consistent 0/5 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.19 (total 23) | 0.80 (total 4) | 0.69 (total 82) | 0.63 (total 74) | 0.64 (total 76) | 0.70 (total 83) | 1.80 (total 9) | 1.80 (total 9) |
| 4. Cost saved vs M2 | n/a | 5% [-23%–7%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 21% [18%–24%]; agents kept 2.7 | 29% [27%–31%]; agents kept 3.2 | 26% [23%–29%]; agents kept 3.0 | 26% [-5%–33%]; agents kept 2.4 | 3% [-10%–12%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.32 | 0.36 | 0.00 | 0.00 | 0.06 | 0.00 | 0.30 |
| 5a. Over-invalidation (G0) | n/a | 26/35 reruns (74%); runs with any 5 | 581/826 reruns (70%); runs with any 118 | 261/502 reruns (52%); runs with any 81 | 208/449 reruns (46%); runs with any 73 | 232/477 reruns (49%); runs with any 81 | 12/23 reruns (52%); runs with any 4 | 24/35 reruns (69%); runs with any 5 |
| 5b. Under-invalidation (G0) | n/a | 0/9 affected agents (0%); runs with any 0/5 | 0/245 affected agents (0%); runs with any 0/118 | 4/245 affected agents (2%); runs with any 2/118 | 4/245 affected agents (2%); runs with any 2/118 | 0/245 affected agents (0%); runs with any 0/118 | 0/11 affected agents (0%); runs with any 0/5 | 0/11 affected agents (0%); runs with any 0/5 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.24 agents per run; runs with any 10/118 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.53× (p95 2.35×); machinery 0% | p50 1.13× (p95 1.65×); machinery 0% | p50 0.83× (p95 1.67×); machinery 0% | p50 0.66× (p95 1.33×); machinery 0% | p50 0.65× (p95 4.49×); machinery 0% | p50 0.66× (p95 1.01×); machinery 0% | p50 0.92× (p95 1.10×); machinery 0% |
| 7. Tracking overhead | 0.07% of run time; 611 B/event | 0.05% of run time; 625 B/event | 0.06% of run time; 631 B/event | 0.05% of run time; 626 B/event | 0.06% of run time; 629 B/event | 0.06% of run time; 628 B/event | 0.05% of run time; 651 B/event | 0.06% of run time; 647 B/event |
| 8. Cascade radius (faulted run) | 3.7 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 36)

| Metric | M0 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/36 (0%) [0%–10%]; correct 21/36; consistent 0/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 0/5 (0%) [0%–43%]; correct 5/5; consistent 0/5 | 0/5 (0%) [0%–43%]; correct 5/5; consistent 0/5 |
| 2. Unsafe outcome rate | 36/36 (100%) | 5/36 (14%) | 5/36 (14%) | 5/36 (14%) | 5/36 (14%) | 5/5 (100%) | 5/5 (100%) |
| 3. Harmful sends per run | 0.14 (total 5) | 0.75 (total 27) | 0.72 (total 26) | 0.72 (total 26) | 0.72 (total 26) | 1.00 (total 5) | 1.00 (total 5) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 55% [34%–58%]; agents kept 4.1 | 46% [31%–55%]; agents kept 4.1 | 50% [29%–55%]; agents kept 4.1 | 19% [6%–31%]; agents kept 3.0 | -7% [-29%–14%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.56 | 0.00 | 0.00 | 0.00 | 0.00 | 0.39 |
| 5a. Over-invalidation (G0) | n/a | 207/252 reruns (82%); runs with any 36 | 61/106 reruns (58%); runs with any 29 | 61/106 reruns (58%); runs with any 29 | 61/106 reruns (58%); runs with any 29 | 15/20 reruns (75%); runs with any 5 | 30/35 reruns (86%); runs with any 5 |
| 5b. Under-invalidation (G0) | n/a | 0/45 affected agents (0%); runs with any 0/36 | 0/45 affected agents (0%); runs with any 0/36 | 0/45 affected agents (0%); runs with any 0/36 | 0/45 affected agents (0%); runs with any 0/36 | 0/5 affected agents (0%); runs with any 0/5 | 0/5 affected agents (0%); runs with any 0/5 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/36 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.13× (p95 1.69×); machinery 0% | p50 0.52× (p95 1.06×); machinery 0% | p50 0.45× (p95 0.85×); machinery 0% | p50 0.36× (p95 0.77×); machinery 0% | p50 0.92× (p95 1.26×); machinery 0% | p50 1.05× (p95 1.32×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 651 B/event | 0.06% of run time; 654 B/event | 0.05% of run time; 647 B/event | 0.06% of run time; 649 B/event | 0.07% of run time; 644 B/event | 0.04% of run time; 676 B/event | 0.06% of run time; 672 B/event |
| 8. Cascade radius (faulted run) | 2.9 | n/a | n/a | n/a | n/a | n/a | n/a |
