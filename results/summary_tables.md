# CS-251 Group 04 (Topic T6) — Experimental Summary Tables

## Table 1: Median Runtime (ms) at n = 1,000,000, m = 20 (Median of 7 Runs)

| Input Family | Outcome | Naïve (ms) | Rabin–Karp (ms) | KMP (ms) |
|---|---|---:|---:|---:|
| adverse_unary | successful | 2012.31 | 2416.56 | 184.63 |
| adverse_unary | unsuccessful | 1077.66 | 170.78 | 119.36 |
| natural_english | successful | 81.81 | 334.49 | 105.20 |
| natural_english | unsuccessful | 74.89 | 162.34 | 59.22 |
| random_sigma2 | successful | 156.96 | 321.21 | 166.66 |
| random_sigma2 | unsuccessful | 190.45 | 323.92 | 207.00 |
| random_sigma26 | successful | 261.97 | 575.03 | 92.69 |
| random_sigma26 | unsuccessful | 105.00 | 257.50 | 91.11 |
| random_sigma4 | successful | 208.43 | 398.06 | 143.94 |
| random_sigma4 | unsuccessful | 228.61 | 441.46 | 288.06 |
| repeated_prefix | successful | 359.72 | 548.20 | 91.93 |
| repeated_prefix | unsuccessful | 354.91 | 166.12 | 95.00 |

## Table 2: Server-Log Case Study (50,000 Lines, All Validated Against Ground Truth & grep -ob)

| Incident Signature | m | Matches | Naïve (ms) | Rabin–Karp (ms) | KMP (ms) | Validated |
|---|---:|---:|---:|---:|---:|---|
| `ERROR 503` | 9 | 47 | 561.67 | 1710.79 | 897.91 | PASS |
| `Failed password for root` | 24 | 31 | 517.14 | 1190.48 | 378.12 | PASS |
| `SQLSTATE[42000]` | 15 | 19 | 423.69 | 1105.98 | 403.24 | PASS |
| `OutOfMemoryError: Java heap space` | 33 | 11 | 399.79 | 1254.68 | 479.26 | PASS |
