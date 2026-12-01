# Stable upgrades, rolling nightlies and Windows GNU

December 2, 2026. The benchmark requested three runs per combination on fresh GitHub-hosted runners. GitHub could not allocate a macOS Arm64 runner for one dtolnay newest-stable sample across four attempts and one separate dispatch. That cell has two measurements. Every other action, runner and setup case has three. Each successful sample appears once in the timings. All 143 measured jobs verified the native compiler and ran a Rust program. The newest-stable jobs also checked the compiler commit against the current Rust stable manifest and compared the installed component lists before and after the upgrade. [Benchmark run](https://github.com/setup-rust/test-setup-rust/actions/runs/46742981906) · [Follow-up dispatch](https://github.com/setup-rust/test-setup-rust/actions/runs/46761768264) · [Raw samples](benchmark.csv) · [Tested setup-rust](https://github.com/setup-rust/setup-rust/tree/41238504836a8911188e3b675b516d58c03e19d0) · [Tested dtolnay/rust-toolchain](https://github.com/dtolnay/rust-toolchain/tree/39008827e6b4319a349e9a42dfc90579dd25f1ca)

## Setup-step timings

| Setup request | setup-rust (s) | dtolnay (s) |
| --- | ---: | ---: |
| Default | 0.11 | 10.89 |
| Exact pin matching the image | 1.30 | 10.87 |
| Cold Rust 1.85.1 | 7.03 | 9.51 |
| Newest stable | 11.59 | 12.78 |

Each cell averages 18 setup steps except dtolnay newest stable, which has 17. Queue cancellations are excluded. Timing ends when compiler verification starts and excludes checkout, queueing and post-job work. The default follows each action’s own selection policy. setup-rust reuses the image’s stable compiler and dtolnay checks upstream stable. Both exact-pin cases request the same compiler. The cold pin disables the action’s remote archive cache. All 35 newest-stable jobs selected Rust 1.100.1. The image already had that release in 1 setup-rust and 0 dtolnay jobs. [Individual samples](benchmark.csv)

## Latest stable upgrade profile

| Runner | setup-rust (s) | dtolnay (s) | Before profile (s) | After profile (s) | Archives reused by rustup after |
| --- | ---: | ---: | ---: | ---: | ---: |
| macos-15 | 9.24 | 9.53 | 8.94 | 7.20 | 5 |
| macos-15-intel | 18.59 | 18.59 | 24.06 | 15.31 | 5 |
| ubuntu-24.04 | 9.16 | 9.12 | 9.22 | 7.86 | 5 |
| ubuntu-24.04-arm | 4.29 | 6.21 | 6.11 | 0.25 | 0 |
| windows-11-arm | 12.57 | 14.73 | 12.26 | 12.72 | 6 |
| windows-2025 | 15.70 | 17.41 | 16.17 | 15.95 | 7 |

For repetitions where both actions started with the same older compiler on the same runner label, latest averaged 12.43 s for setup-rust and 13.17 s for dtolnay (16 matched jobs each). [Raw samples](benchmark.csv)

The first two timing columns come from the repeated benchmark. The profile columns are separate instrumented runs of setup-rust with one fresh VM per runner and revision. Node recorded fetch, verification, local archive service and child process events. Rustup debug logs recorded archive reuse. The pre-change workflow also profiled dtolnay on the six runner types. Ubuntu Arm64 already had the newest stable in the after profile and required only a signed metadata check. On Intel macOS the three benchmark samples ranged from 14.71 to 20.68 s for setup-rust and 11.14 to 32.01 s for dtolnay. Their respective medians were 20.37 and 12.63 s. [Before profiles](https://github.com/setup-rust/test-setup-rust/actions/runs/46741875703) · [After profiles](https://github.com/setup-rust/test-setup-rust/actions/runs/46742982019) · [Profile events summarized by runner](latest-profile.csv)

On Intel macOS the signature check had finished 0.38 s into setup. Before the change, the last archive finished crossing the local server at 9.83 s, and rustup finished at 23.99 s. The profile shows time spent downloading and copying verified archives through the local server and then in rustup’s upgrade of the installed components. Those components included rustfmt and Clippy as well as the compiler, Cargo and standard library. [Before profile](https://github.com/setup-rust/test-setup-rust/actions/runs/46741875703)

For an outdated stable toolchain on a hosted runner, setup-rust now downloads the installed components concurrently into rustup’s content-addressed download directory. Each archive is checked against the signed manifest. Rustup validates the files again and manages the upgrade. In the Intel follow-up it reused 5 archives, the last download finished at 3.71 s, and rustup exited at 15.28 s. [After profile](https://github.com/setup-rust/test-setup-rust/actions/runs/46742982019)

## Default setup on the same VM

Each runner alternated 20 before-and-after pairs in fresh Node processes. The guard checked that the preinstalled path worked with network access blocked and only allowed the compiler version probe. Across 120 pairs the median after-minus-before change was -1.18 ms. The per-runner paired changes were all below zero. [Paired timing run](https://github.com/setup-rust/test-setup-rust/actions/runs/46742981786) · [Raw pairs](default-pairs.csv)

| Runner | Before median (ms) | After median (ms) | Median paired change (ms) |
| --- | ---: | ---: | ---: |
| macos-15 | 66.90 | 66.11 | -1.30 |
| macos-15-intel | 139.49 | 141.21 | -2.88 |
| ubuntu-24.04 | 47.65 | 46.05 | -1.60 |
| ubuntu-24.04-arm | 39.80 | 39.68 | -0.50 |
| windows-11-arm | 175.17 | 172.43 | -2.22 |
| windows-2025 | 99.52 | 100.03 | -0.62 |

## Functional checks

- **Rolling nightly.** The test started with the actual October 27, 2020 nightly installed, then requested rustfmt. Rustup skipped the October 27 and 26 builds and installed the signed October 25 build. It ran rustfmt, compiled and executed a program. Requesting rustfmt on the exact October 27 pin failed as expected, and the working rolling toolchain still ran. [Nightly job](https://github.com/setup-rust/test-setup-rust/actions/runs/46742981989/job/142984908730)
- **Release rollout.** The first response paired the current stable manifest with the genuine signature from Rust 1.85.1. Setup rejected it, fetched fresh metadata after two seconds, verified the signature and installed the compiler matching the published commit. A local test covers exhausting all five attempts and immediate rejection for immutable pins and other integrity errors. [Rollout job](https://github.com/setup-rust/test-setup-rust/actions/runs/46742981989/job/142984909490) · [Distribution tests](https://github.com/setup-rust/setup-rust/blob/41238504836a8911188e3b675b516d58c03e19d0/test/distribution.test.ts)
- **Windows GNU C dependency.** Cargo’s cc crate compiled a C source file with the runner’s MinGW GCC, archived it, and linked it into a Rust test that called the exported function. Windows Server 2022 passed with GCC 14.2. Windows Server 2025 and windows-latest passed with GCC 15.2. The fixture exercises the C compiler and linker used by cc-rs. The original issue also involved Julia headers and jlrs-sys. [Windows jobs](https://github.com/setup-rust/test-setup-rust/actions/runs/46742982042) · [C fixture](../../fixtures/windows-gnu-c) · [Original report](https://github.com/dtolnay/rust-toolchain/issues/173)
