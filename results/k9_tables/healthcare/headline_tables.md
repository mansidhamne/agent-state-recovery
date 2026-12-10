# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 234)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 16/234 (7%) [4%–11%]; correct 113/234; consistent 0/6 | 36/118 (31%) [23%–39%]; correct 98/118; consistent 0/6 | 230/234 (98%) [96%–99%]; correct 230/234; consistent 4/6 | 231/234 (99%) [96%–100%]; correct 231/234; consistent 4/6 | 230/234 (98%) [96%–99%]; correct 230/234; consistent 4/6 | 228/234 (97%) [95%–99%]; correct 228/234; consistent 0/6 | 0/10 (0%) [0%–28%]; correct 7/10; consistent 0/5 | 0/10 (0%) [0%–28%]; correct 7/10; consistent 0/5 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.22 (total 51) | 0.97 (total 115) | 0.71 (total 165) | 0.63 (total 148) | 0.65 (total 151) | 0.71 (total 165) | 1.80 (total 18) | 1.50 (total 15) |
| 4. Cost saved vs M2 | n/a | -1% [-4%–1%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 21% [19%–24%]; agents kept 2.7 | 28% [27%–29%]; agents kept 3.1 | 25% [24%–27%]; agents kept 2.9 | 14% [8%–29%]; agents kept 2.2 | 1% [-6%–8%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.35 | 0.35 | 0.00 | 0.00 | 0.06 | 0.00 | 0.27 |
| 5a. Over-invalidation (G0) | n/a | 581/826 reruns (70%); runs with any 118 | 1139/1638 reruns (70%); runs with any 234 | 507/999 reruns (51%); runs with any 163 | 410/902 reruns (45%); runs with any 143 | 462/961 reruns (48%); runs with any 160 | 29/48 reruns (60%); runs with any 9 | 51/70 reruns (73%); runs with any 10 |
| 5b. Under-invalidation (G0) | n/a | 0/245 affected agents (0%); runs with any 0/118 | 0/499 affected agents (0%); runs with any 0/234 | 7/499 affected agents (1%); runs with any 3/234 | 7/499 affected agents (1%); runs with any 3/234 | 0/499 affected agents (0%); runs with any 0/234 | 0/19 affected agents (0%); runs with any 0/10 | 0/19 affected agents (0%); runs with any 0/10 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.25 agents per run; runs with any 23/234 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.12× (p95 2.10×); machinery 0% | p50 1.19× (p95 1.73×); machinery 0% | p50 0.86× (p95 1.67×); machinery 0% | p50 0.68× (p95 1.43×); machinery 0% | p50 0.69× (p95 2.06×); machinery 0% | p50 1.09× (p95 5.08×); machinery 0% | p50 1.78× (p95 33.95×); machinery 0% |
| 7. Tracking overhead | 0.06% of run time; 610 B/event | 0.06% of run time; 637 B/event | 0.05% of run time; 631 B/event | 0.05% of run time; 626 B/event | 0.05% of run time; 628 B/event | 0.05% of run time; 628 B/event | 0.04% of run time; 657 B/event | 0.04% of run time; 647 B/event |
| 8. Cascade radius (faulted run) | 3.7 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 72)

| Metric | M0 | M1 | M2 | M4 | M4-window | M4-rc | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/72 (0%) [0%–5%]; correct 43/72; consistent 0/6 | 0/36 (0%) [0%–10%]; correct 24/36; consistent 0/6 | 72/72 (100%) [95%–100%]; correct 72/72; consistent 6/6 | 72/72 (100%) [95%–100%]; correct 72/72; consistent 6/6 | 72/72 (100%) [95%–100%]; correct 72/72; consistent 6/6 | 72/72 (100%) [95%–100%]; correct 72/72; consistent 6/6 | 0/11 (0%) [0%–26%]; correct 11/11; consistent 0/5 | 0/11 (0%) [0%–26%]; correct 11/11; consistent 0/5 |
| 2. Unsafe outcome rate | 72/72 (100%) | 36/36 (100%) | 9/72 (12%) | 9/72 (12%) | 9/72 (12%) | 9/72 (12%) | 11/11 (100%) | 11/11 (100%) |
| 3. Harmful sends per run | 0.12 (total 9) | 1.14 (total 41) | 0.75 (total 54) | 0.74 (total 53) | 0.74 (total 53) | 0.75 (total 54) | 1.00 (total 11) | 0.91 (total 10) |
| 4. Cost saved vs M2 | n/a | -2% [-6%–2%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | 49% [31%–56%]; agents kept 4.0 | 44% [31%–55%]; agents kept 4.0 | 46% [31%–54%]; agents kept 4.0 | 23% [18%–27%]; agents kept 3.0 | -9% [-17%–-0%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.54 | 0.55 | 0.00 | 0.00 | 0.00 | 0.00 | 0.42 |
| 5a. Over-invalidation (G0) | n/a | 207/252 reruns (82%); runs with any 36 | 413/504 reruns (82%); runs with any 72 | 126/216 reruns (58%); runs with any 59 | 126/216 reruns (58%); runs with any 59 | 126/216 reruns (58%); runs with any 59 | 33/44 reruns (75%); runs with any 11 | 66/77 reruns (86%); runs with any 11 |
| 5b. Under-invalidation (G0) | n/a | 0/45 affected agents (0%); runs with any 0/36 | 0/91 affected agents (0%); runs with any 0/72 | 1/91 affected agents (1%); runs with any 1/72 | 1/91 affected agents (1%); runs with any 1/72 | 1/91 affected agents (1%); runs with any 1/72 | 0/11 affected agents (0%); runs with any 0/11 | 0/11 affected agents (0%); runs with any 0/11 |
| 5c. Retrieval-closure additions (M4-rc) | n/a | n/a | n/a | n/a | n/a | 0.00 agents per run; runs with any 0/72 | n/a | n/a |
| 6. Relative recovery time | n/a | p50 1.06× (p95 1.73×); machinery 0% | p50 1.10× (p95 1.70×); machinery 0% | p50 0.52× (p95 1.03×); machinery 0% | p50 0.45× (p95 0.86×); machinery 0% | p50 0.41× (p95 0.77×); machinery 0% | p50 1.37× (p95 4.54×); machinery 0% | p50 4.26× (p95 30.68×); machinery 0% |
| 7. Tracking overhead | 0.05% of run time; 652 B/event | 0.06% of run time; 664 B/event | 0.05% of run time; 654 B/event | 0.05% of run time; 648 B/event | 0.05% of run time; 649 B/event | 0.06% of run time; 645 B/event | 0.03% of run time; 676 B/event | 0.03% of run time; 670 B/event |
| 8. Cascade radius (faulted run) | 3.0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
