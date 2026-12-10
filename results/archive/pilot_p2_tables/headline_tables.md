# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 2)

| Metric | M0 | M2 | M4 | M4-window | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/2 (0%) [0%–66%]; correct 0/2; consistent 0/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 22% [21%–22%]; agents kept 1.0 | 22% [17%–26%]; agents kept 1.0 | 19% [13%–26%]; agents kept 1.0 | -2% [-7%–3%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.21 | 0.00 | 0.00 | 0.00 | 0.19 |
| 6. Relative recovery time | n/a | p50 1.15× (p95 1.17×); machinery 0% | p50 0.82× (p95 0.86×); machinery 0% | p50 0.72× (p95 0.77×); machinery 0% | p50 0.78× (p95 0.94×); machinery 0% | p50 1.50× (p95 2.01×); machinery 0% |
| 7. Tracking overhead | 0.10% of run time; 618 B/event | 0.09% of run time; 628 B/event | 0.10% of run time; 617 B/event | 0.12% of run time; 627 B/event | 0.11% of run time; 633 B/event | 0.10% of run time; 640 B/event |
| 8. Cascade radius (faulted run) | 3.0 | n/a | n/a | n/a | n/a | n/a |

### primary-adversarial (n per mode = 2)

| Metric | M0 | M2 | M4 | M4-window | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/2 (0%) [0%–66%]; correct 2/2; consistent 0/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 | 2/2 (100%) [34%–100%]; correct 2/2; consistent 2/2 |
| 2. Unsafe outcome rate | 2/2 (100%) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| 3. Harmful sends per run | 0.00 (total 0) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) | 0.50 (total 1) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 44% [41%–47%]; agents kept 3.0 | 47% [45%–48%]; agents kept 3.0 | 46% [42%–50%]; agents kept 3.0 | 3% [-3%–9%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.58 | 0.00 | 0.00 | 0.00 | 0.61 |
| 6. Relative recovery time | n/a | p50 0.89× (p95 0.91×); machinery 0% | p50 0.49× (p95 0.53×); machinery 0% | p50 0.42× (p95 0.46×); machinery 0% | p50 0.42× (p95 0.45×); machinery 0% | p50 1.02× (p95 1.18×); machinery 0% |
| 7. Tracking overhead | 0.10% of run time; 636 B/event | 0.10% of run time; 636 B/event | 0.08% of run time; 629 B/event | 0.10% of run time; 629 B/event | 0.10% of run time; 635 B/event | 0.11% of run time; 640 B/event |
| 8. Cascade radius (faulted run) | 2.0 | n/a | n/a | n/a | n/a | n/a |

### stress (n per mode = 4)

| Metric | M0 | M2 | M4 | M4-window | M4-noworld | M2-boardonly |
|---|---|---|---|---|---|---|
| 1. Clean recovery rate | 0/4 (0%) [0%–49%]; correct 0/4; consistent 0/2 | 4/4 (100%) [51%–100%]; correct 4/4; consistent 2/2 | 4/4 (100%) [51%–100%]; correct 4/4; consistent 2/2 | 4/4 (100%) [51%–100%]; correct 4/4; consistent 2/2 | 2/4 (50%) [15%–85%]; correct 2/4; consistent 0/2 | 2/4 (50%) [15%–85%]; correct 2/4; consistent 0/2 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.50 (total 2) | 0.50 (total 2) | 0.50 (total 2) | 0.50 (total 2) | 1.00 (total 4) | 1.00 (total 4) |
| 4. Cost saved vs M2 | n/a | 0% [0%–0%]; agents kept 0.0 | 14% [1%–15%]; agents kept 0.8 | 25% [15%–29%]; agents kept 1.5 | 10% [3%–24%]; agents kept 0.8 | 2% [-16%–3%]; agents kept 0.0 |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.14 | 0.00 | 0.00 | 0.00 | 0.14 |
| 6. Relative recovery time | n/a | p50 1.06× (p95 1.12×); machinery 0% | p50 0.81× (p95 2.18×); machinery 0% | p50 0.76× (p95 1.70×); machinery 0% | p50 0.72× (p95 0.90×); machinery 0% | p50 1.12× (p95 1.34×); machinery 0% |
| 7. Tracking overhead | 0.41% of run time; 628 B/event | 0.10% of run time; 634 B/event | 0.09% of run time; 631 B/event | 0.09% of run time; 631 B/event | 0.13% of run time; 637 B/event | 0.11% of run time; 640 B/event |
| 8. Cascade radius (faulted run) | 3.8 | n/a | n/a | n/a | n/a | n/a |

### Ablation: what fixing the files buys (FA4, FD1)

| Cell | Mode | Clean recovery | Correct | Bad input files left (mean) |
|---|---|---|---|---|
| FA4xA1 | M2 | 2/2 | 2/2 | 0.00 |
| FA4xA1 | M4 | 2/2 | 2/2 | 0.00 |
| FA4xA1 | M4-noworld | 0/2 | 0/2 | 1.00 |
| FA4xA1 | M2-boardonly | 0/2 | 0/2 | 1.00 |
