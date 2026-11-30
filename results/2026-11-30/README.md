# Rust setup measurements

Times are wall-clock seconds from the first setup log line to the first verification log line. Checkout, queueing, post-job uploads and compilation are outside this interval. Only jobs that passed verification on the image’s native compiler host contribute times.

The default cases follow each action’s stable-version policy. setup-rust used the image’s stable compiler. dtolnay checked upstream stable and could install a newer release. Both exact-pin cases requested identical compiler versions per runner.

## Setup Rust and dtolnay

Each cell gives mean seconds for setup-rust / dtolnay on a fresh runner.

| Runner | Default | Pin matching image | Cold 1.85.1 |
| --- | ---: | ---: | ---: |
| ubuntu-24.04 | 0.06 / 9.09 | 0.71 / 7.86 | 6.91 / 6.78 |
| ubuntu-24.04-arm | 0.06 / 6.07 | 0.12 / 5.51 | 8.32 / 6.76 |
| macos-15-intel | 0.27 / 19.21 | 6.16 / 13.90 | 18.33 / 15.62 |
| macos-15 | 0.13 / 10.92 | 1.28 / 8.89 | 7.44 / 8.33 |
| windows-2025 | 0.13 / 19.01 | 0.58 / 11.18 | 8.07 / 10.67 |
| windows-11-arm | 0.23 / 13.30 | 0.73 / 10.23 | 8.83 / 10.01 |

## Public actions

Each cell gives mean seconds across successful native jobs and the sample count. The first two actions have repeated measurements. The other three have one sample per runner and case. Host failures can change the mix of runners in an average.

| Action | Default | Pin matching image | Cold 1.85.1 |
| --- | ---: | ---: | ---: |
| setup-rust | 0.15 (n=18) | 1.60 (n=18) | 9.65 (n=18) |
| dtolnay | 12.93 (n=18) | 9.59 (n=18) | 9.69 (n=18) |
| actions-rust-lang | 18.10 (n=6) | 16.34 (n=6) | 15.90 (n=6) |
| hecrj | 12.55 (n=4) | 20.33 (n=4) | 23.89 (n=4) |
| moonrepo | 77.22 (n=6) | 206.32 (n=5) | 74.86 (n=6) |

## Runner toolchains

These are rustup installations observed before setup. Jobs using the same label can receive different image revisions during a rollout.

| Runner | Image revision | Installed toolchain and compiler |
| --- | --- | --- |
| macos-15 | macos15/20261123.0558.1 | stable-aarch64-apple-darwin rustc 1.100.0 (0ef1bc386 2026-11-09) |
| macos-15-intel | macos15/20260824.0482.1 | stable-x86_64-apple-darwin rustc 1.98.0 (88d9e12ae 2026-08-18) |
| ubuntu-24.04 | ubuntu24/20261122.23.1 | stable-x86_64-unknown-linux-gnu rustc 1.100.0 (0ef1bc386 2026-11-09) |
| ubuntu-24.04-arm | ubuntu24-arm64/20261122.193.1 | stable-aarch64-unknown-linux-gnu rustc 1.100.0 (0ef1bc386 2026-11-09) |
| windows-11-arm | win11-vs2026-arm64/20261123.225.2 | stable-aarch64-pc-windows-msvc rustc 1.100.0 (0ef1bc386 2026-11-09) |
| windows-2025 | win25-vs2026/20261123.321.1 | stable-x86_64-pc-windows-msvc rustc 1.100.0 (0ef1bc386 2026-11-09) |

The inventory found no Rust-named directory at the top of `RUNNER_TOOL_CACHE` on these jobs.

## Public v1 cache restore

Fresh jobs requested Rust 1.85.1 after priming the repository cache. The source is the action’s recorded output.

| Runner | Seed seconds | v1 source | v1 seconds | Result |
| --- | ---: | --- | ---: | --- |
| macos-15 | [9.03](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150211137) | cache | 11.44 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166326122) |
| macos-15-intel | [11.44](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150211408) | cache | 33.28 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166325716) |
| ubuntu-24.04 | [7.24](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150211350) | cache | 7.08 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166326097) |
| ubuntu-24.04-arm | [6.86](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150210833) | cache | 7.56 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166326382) |
| windows-11-arm | [8.78](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150211283) | cache | 11.84 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166326353) |
| windows-2025 | [7.00](https://github.com/setup-rust/test-setup-rust/actions/runs/46504272964/job/142150211094) | cache | 10.62 | [success](https://github.com/setup-rust/test-setup-rust/actions/runs/46508830675/job/142166326337) |

## Measured revisions

- actions-rust-lang/setup-rust-toolchain at [`a188e68d`](https://github.com/actions-rust-lang/setup-rust-toolchain/tree/a188e68d0fd2bd36ad51dccb2b07ba6e75105f30)
- dtolnay/rust-toolchain at [`39008827`](https://github.com/dtolnay/rust-toolchain/tree/39008827e6b4319a349e9a42dfc90579dd25f1ca)
- hecrj/setup-rust-action at [`110f3674`](https://github.com/hecrj/setup-rust-action/tree/110f36749599534ca96628b82f52ae67e5d95a3c)
- moonrepo/setup-rust at [`abb2d323`](https://github.com/moonrepo/setup-rust/tree/abb2d32350334249b178c401e5ec5836e0cd88d3)
- setup-rust/setup-rust at [`cb760839`](https://github.com/setup-rust/setup-rust/tree/cb7608398a18581eace3035f3b88ede3add291b9)

## Verification failures

- hecrj / cold-pin / windows-11-arm / sample 1 (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128326052)
- hecrj / cold-pin / windows-2025 / sample 1 (different-host, selected `x86_64-pc-windows-gnu` on `x86_64-pc-windows-msvc`). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128326349)
- hecrj / default / windows-11-arm / sample 1 (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128325994)
- hecrj / default / windows-2025 / sample 1 (different-host, selected `x86_64-pc-windows-gnu` on `x86_64-pc-windows-msvc`). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128326079)
- hecrj / image-pin / windows-11-arm / sample 1 (failure). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128326024)
- hecrj / image-pin / windows-2025 / sample 1 (different-host, selected `x86_64-pc-windows-gnu` on `x86_64-pc-windows-msvc`). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/job/142128326281)
- moonrepo / image-pin / macos-15 / sample 1 (cancelled-during-setup). [Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/46510988516/job/142173939721)

[Public-action run](https://github.com/setup-rust/test-setup-rust/actions/runs/46498080470/attempts/1) · [Repeated comparison](https://github.com/setup-rust/test-setup-rust/actions/runs/46502935661/attempts/1)

[Capacity retry 1](https://github.com/setup-rust/test-setup-rust/actions/runs/46510988516/attempts/1) · [Capacity retry 2](https://github.com/setup-rust/test-setup-rust/actions/runs/46502935661/attempts/2)

Raw measurements are available in [public-actions.csv](public-actions.csv), [repeated.csv](repeated.csv), [macos-retry.csv](macos-retry.csv), [paired-retry.csv](paired-retry.csv), [v1-consumer.csv](v1-consumer.csv), [cache-seed.csv](cache-seed.csv).

A repeat supplies the sample only when GitHub cancelled the original job before measurement. Original and repeat records are included in the CSV files.
