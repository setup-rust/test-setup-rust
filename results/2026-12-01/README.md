# Cold Rust installs

Across six GitHub-hosted runner types, setting up a fresh Rust 1.85.1 toolchain averaged **8.44 s** with parallel extraction and **8.93 s** with v1.0.0 (5.5% less time). Both used the original Rust distribution.

- Baseline [setup-rust/setup-rust@6edfecac](https://github.com/setup-rust/setup-rust/tree/6edfecacb34ac44250ac6499857e7e1d0cd69b13)
- Optimized action [setup-rust/setup-rust@5b8cd5eb](https://github.com/setup-rust/setup-rust/tree/5b8cd5eb1e2bcaae5493218531c6c14a546cda69)

## Setup step timings

Mean seconds from the first setup log line to the first verification log line. Fresh jobs checked the compiler version and native host, invoked Cargo with the exact pin, and compiled and ran a program. Checkout, queueing, post-job work and the verification step are outside the timer.

| Action | Default | Pin matching image | Cold 1.85.1 |
| --- | ---: | ---: | ---: |
| v1.0.0 | 0.15 (n=18) | 1.10 (n=18) | 8.93 (n=18) |
| Parallel install | 0.13 (n=18) | 1.17 (n=18) | 8.44 (n=18) |
| dtolnay | 11.91 (n=18) | 9.65 (n=18) | 8.61 (n=18) |

Across the 18 cold jobs per action, median times were 8.22 s for v1.0.0, 6.33 s for the parallel install and 8.06 s for dtolnay.

Each action uses its normal stable-version policy for the default case. Both exact-pin cases request the same compiler version on a given runner. The cold 1.85.1 case disables the action’s archive cache.

| Cold 1.85.1 by runner | v1.0.0 | Parallel install | dtolnay |
| --- | ---: | ---: | ---: |
| ubuntu-24.04 | 7.25 | 4.49 | 7.35 |
| ubuntu-24.04-arm | 6.72 | 5.19 | 6.77 |
| macos-15-intel | 13.73 | 17.57 | 11.16 |
| macos-15 | 7.24 | 5.62 | 7.82 |
| windows-2025 | 8.99 | 6.42 | 8.97 |
| windows-11-arm | 9.65 | 11.34 | 9.57 |

### Paired cold installs on Intel macOS and Windows Arm64

These two runners had slower optimized means in the independent-job comparison. Two additional VMs per runner each ran four alternating pairs. Every install started with an empty pin, rustup download directory and action cache, and reused the VM’s original stable compiler. The timer covered the Node action process. Each install downloaded from upstream and compiled and ran a program. The VM and network path were shared within each pair.

| Runner | v1 mean (s) | Parallel mean (s) | Median paired difference (s) | Parallel faster |
| --- | ---: | ---: | ---: | ---: |
| macos-15-intel | 12.66 | 8.85 | -3.60 | 8/8 |
| windows-11-arm | 7.20 | 6.12 | -0.80 | 8/8 |

### With cache lookups enabled

A second cold pin, Rust 1.83.0, exercised normal cache reads. Each successful job required a distribution download and suppressed post-job uploads so the next sample also saw a miss.

| Cold 1.83.0 | Mean seconds |
| --- | ---: |
| v1.0.0 | 8.58 (n=6) |
| Parallel install | 8.06 (n=18) |

## Cold install profiles

One additional instrumented job per revision and runner recorded process, HTTP and archive events, without warming the image compiler first. The v1 tail runs from the last archive served locally to rustup exit and includes remaining checksum, extraction and installation work. The parallel extraction interval runs from the first tar process start to the last tar exit. Downloads and extractions overlap.

| Runner | v1 total (s) | v1 tail (s) | Parallel total (s) | Parallel extraction interval (s) |
| --- | ---: | ---: | ---: | ---: |
| ubuntu-24.04 | 9.51 | 7.66 | 6.63 | 6.15 |
| ubuntu-24.04-arm | 9.53 | 4.60 | 5.29 | 4.94 |
| macos-15-intel | 23.54 | 17.09 | 10.82 | 9.78 |
| macos-15 | 7.25 | 5.06 | 4.76 | 4.08 |
| windows-2025 | 11.38 | 6.56 | 6.11 | 3.98 |
| windows-11-arm | 11.72 | 5.20 | 7.50 | 5.08 |

A separate trial fetched the larger upstream gzip archives. It averaged 9.81 s for cold 1.85.1. Slow transfers could offset the faster decompression. The parallel installer keeps Rust’s smaller XZ archives when they are supplied and uses Zstandard when available.

## Default setup on the same VM

Twenty pairs per runner launched each bundled action in a fresh Node 24 process. Execution order alternated. Both revisions selected the preinstalled compiler during a separate warm-up with fetch disabled. The last column is the median of individual paired differences. Negative values favor the parallel installer.

| Runner | v1 median (ms) | Parallel median (ms) | Paired difference (ms) |
| --- | ---: | ---: | ---: |
| ubuntu-24.04 | 40.79 | 40.86 | +0.39 |
| ubuntu-24.04-arm | 223.42 | 234.85 | +5.35 |
| macos-15-intel | 109.59 | 109.16 | +0.10 |
| macos-15 | 86.42 | 76.56 | -7.43 |
| windows-2025 | 69.66 | 70.45 | +0.92 |
| windows-11-arm | 184.12 | 183.58 | +0.11 |

Across 120 pairs the median change was +0.29 ms. The optimized process took longer in 65 pairs.

## Other public actions

One job per action, case and runner. Only verified native-host successes contribute to the means. Actions with extra default tools or Cargo build caching include that work in their setup time.

| Action | Default | Pin matching image | Cold 1.85.1 |
| --- | ---: | ---: | ---: |
| actions-rust-lang | 16.86 (n=6) | 13.92 (n=6) | 14.84 (n=6) |
| hecrj | 12.26 (n=4) | 23.92 (n=4) | 22.74 (n=4) |
| moonrepo | 19.80 (n=6) | 15.09 (n=6) | 12.30 (n=5) |

- hecrj / cold-pin / windows-11-arm (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219712993)
- hecrj / cold-pin / windows-2025 (failure, selected x86_64-pc-windows-gnu on x86_64-pc-windows-msvc). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219712893)
- hecrj / default / windows-11-arm (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219713257)
- hecrj / default / windows-2025 (failure, selected x86_64-pc-windows-gnu on x86_64-pc-windows-msvc). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219712996)
- hecrj / image-pin / windows-11-arm (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219712807)
- hecrj / image-pin / windows-2025 (failure, selected x86_64-pc-windows-gnu on x86_64-pc-windows-msvc). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219712918)
- moonrepo / cold-pin / ubuntu-24.04 (cancelled-during-setup). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567/job/142219713974)

## Measurements

Each CSV records its run ID. Benchmark records also include job IDs, action revisions, source, host and image versions. The controls CSV includes the gzip trial. One unused matching-pin job in that trial was cancelled before it acquired a runner. All v1.0.0 and dtolnay control samples completed. The cache control uses the v1.0.0 rows.

- [cache-control.csv](cache-control.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46526090348)
- [cold-pairs.csv](cold-pairs.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46533252432)
- [controls.csv](controls.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46523904706)
- [default-pairs.csv](default-pairs.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46526548485)
- [final.csv](final.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46526548645)
- [peers.csv](peers.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46523905567)
- [profile-gzip.csv](profile-gzip.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46523904206)
- [profile-parallel.csv](profile-parallel.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46526548154)
- [profile-v1.csv](profile-v1.csv) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/46523189614)
