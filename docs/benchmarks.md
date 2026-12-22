# Benchmarks

Written by `scripts/bench.py`, one run each. Time is wall-clock time, and memory the peak of the largest process.
Every proof is by CaDiCaL 3.0.1 (`--lrat --no-binary`), and every checker reads the same file.
Batalgaa may take 4 GiB: "undecided" means that this was not enough.
Other programs may have been running, so small differences mean nothing.

Machine: Intel(R) Xeon(R) Processor @ 2.30GHz, 4 cores, 16 GiB, Linux, Python 3.13.18

| formula | proof | clauses added | CaDiCaL solves | Batalgaa | Batalgaa, both kernels | plain Python | lrat-check (C) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random 3-SAT, 100 variables | 0.05 MB | 607 | 0.01 s | 2.73 s, 165 MB | 6.01 s, 196 MB | 0.03 s, 22 MB | 0.03 s, 34 MB |
| random 3-SAT, 150 variables | 0.44 MB | 3,944 | 0.05 s | 4.13 s, 302 MB | 8.31 s, 354 MB | 0.12 s, 22 MB | 0.03 s, 34 MB |
| random 3-SAT, 200 variables | 1.58 MB | 11,503 | 0.18 s | 6.27 s, 712 MB | 12.61 s, 753 MB | 0.31 s, 38 MB | 0.06 s, 34 MB |
| random 3-SAT, 230 variables | 7.03 MB | 44,356 | 0.88 s | 21.45 s, 2444 MB | 42.74 s, 2629 MB | 1.58 s, 117 MB | 0.19 s, 34 MB |
| random 3-SAT, 250 variables | 10.16 MB | 62,697 | 1.55 s | 28.97 s, 3407 MB | 62.09 s, 3783 MB | 2.23 s, 167 MB | 0.24 s, 35 MB |
| random 3-SAT, 255 variables | 20.80 MB | 121,111 | 3.35 s | undecided: limit | undecided: limit | 4.15 s, 315 MB | 0.51 s, 35 MB |
| pigeonhole, 7 holes | 0.75 MB | 7,010 | 0.06 s | 3.53 s, 420 MB | 6.87 s, 486 MB | 0.15 s, 24 MB | 0.04 s, 34 MB |
| pigeonhole, 8 holes | 7.09 MB | 55,111 | 0.50 s | 17.11 s, 2321 MB | 39.25 s, 2609 MB | 1.38 s, 120 MB | 0.18 s, 34 MB |
| parity, 20 variables | 0.76 MB | 7,975 | 0.04 s | 3.79 s, 413 MB | 6.63 s, 464 MB | 0.13 s, 24 MB | 0.03 s, 34 MB |
| chain, 1000 variables | 0.03 MB | 1,000 | 0.00 s | 2.21 s, 165 MB | 4.61 s, 199 MB | 0.02 s, 22 MB | 0.02 s, 34 MB |
| chain, 10000 variables | 0.41 MB | 10,000 | 0.01 s | 3.28 s, 427 MB | 7.88 s, 476 MB | 0.05 s, 23 MB | 0.02 s, 34 MB |
| chain, 30000 variables | 1.29 MB | 30,000 | 0.03 s | 7.18 s, 1173 MB | 19.22 s, 1217 MB | 0.21 s, 40 MB | 0.04 s, 35 MB |
