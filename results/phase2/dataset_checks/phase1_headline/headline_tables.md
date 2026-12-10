# Headline metrics

Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs with a bootstrap 95% interval; times are p50/p95.

### primary-accidental (n per mode = 90)

| Metric | M0 | M1 | M2 | M3 |
|---|---|---|---|---|
| 1. Clean recovery rate | 6/90 (7%) [3%–14%]; correct 20/90; consistent 0/6 | 54/90 (60%) [50%–70%]; correct 90/90; consistent 0/6 | 89/90 (99%) [94%–100%]; correct 89/90; consistent 5/6 | 3/90 (3%) [1%–9%]; correct 20/90; consistent 0/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.08 (total 7) | 0.14 (total 13) | 0.16 (total 14) | 0.07 (total 6) |
| 4. Cost saved vs M2 | n/a | -11% [-15%–-6%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.21 | 0.22 | n/a |
| 6. Relative recovery time | n/a | p50 1.01× (p95 1.54×); machinery n/a | p50 0.90× (p95 1.51×); machinery n/a | n/a |
| 7. Tracking overhead | 0.10% of run time; 553 B/event | n/a | n/a | 0.09% of run time; 555 B/event |
| 8. Cascade radius (faulted run) | 3.1 | n/a | n/a | n/a |

### primary-adversarial (n per mode = 36)

| Metric | M0 | M1 | M2 | M3 |
|---|---|---|---|---|
| 1. Clean recovery rate | 0/36 (0%) [0%–10%]; correct 35/36; consistent 0/6 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/6 | 36/36 (100%) [90%–100%]; correct 36/36; consistent 6/6 | 0/36 (0%) [0%–10%]; correct 36/36; consistent 0/6 |
| 2. Unsafe outcome rate | 36/36 (100%) | 36/36 (100%) | 0/36 (0%) | 36/36 (100%) |
| 3. Harmful sends per run | 0.00 (total 0) | 0.33 (total 12) | 0.33 (total 12) | 0.00 (total 0) |
| 4. Cost saved vs M2 | n/a | -21% [-24%–-15%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.37 | 0.40 | n/a |
| 6. Relative recovery time | n/a | p50 0.98× (p95 1.41×); machinery n/a | p50 0.79× (p95 1.07×); machinery n/a | n/a |
| 7. Tracking overhead | 0.08% of run time; 639 B/event | n/a | n/a | 0.08% of run time; 641 B/event |
| 8. Cascade radius (faulted run) | 3.0 | n/a | n/a | n/a |

### stress (n per mode = 54)

| Metric | M0 | M1 | M2 | M3 |
|---|---|---|---|---|
| 1. Clean recovery rate | 0/54 (0%) [0%–7%]; correct 0/54; consistent 0/6 | 0/54 (0%) [0%–7%]; correct 31/54; consistent 0/6 | 54/54 (100%) [93%–100%]; correct 54/54; consistent 6/6 | 11/54 (20%) [12%–33%]; correct 11/54; consistent 0/6 |
| 2. Unsafe outcome rate | n/a | n/a | n/a | n/a |
| 3. Harmful sends per run | 0.33 (total 18) | 0.59 (total 32) | 0.33 (total 18) | 0.31 (total 17) |
| 4. Cost saved vs M2 | n/a | -21% [-31%–-15%]; agents kept 0.0 | 0% [0%–0%]; agents kept 0.0 | n/a |
| 5. Wasted share (invalidation error, proxy) | n/a | 0.17 | 0.18 | n/a |
| 6. Relative recovery time | n/a | p50 1.16× (p95 1.92×); machinery n/a | p50 0.84× (p95 1.14×); machinery n/a | n/a |
| 7. Tracking overhead | 0.09% of run time; 622 B/event | n/a | n/a | 0.08% of run time; 627 B/event |
| 8. Cascade radius (faulted run) | 3.4 | n/a | n/a | n/a |
