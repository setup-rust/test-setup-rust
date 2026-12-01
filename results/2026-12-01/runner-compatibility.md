# Runner compatibility and setup times

December 1, 2026. All 20 GitHub-hosted labels compiled and ran a native Rust program with the default compiler and Rust 1.85.1. Each reused the exact pin on the next setup. The same checks passed in ten clean Linux container environments and on two registered self-hosted runners. [Tested action](https://github.com/setup-rust/setup-rust/tree/c293905c7f566d065af9910b8ca4df049180defe) · [Compatibility run](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382) · [Self-hosted run](https://github.com/setup-rust/test-setup-rust/actions/runs/46583137750)

## GitHub-hosted runners

The installed column shows the runner’s stable rustup toolchain before setup. The default column shows the version selected by the action. Every label downloaded Rust 1.85.1 from upstream with the action’s archive cache disabled. On the six benchmark images, rustup listed only the native stable toolchain. None had a top-level Rust directory in the GitHub runner tool cache. [Full benchmark inventories](runner-comparison.csv)

| Workflow label | Compiler host | Installed stable | Default | Evidence |
| --- | --- | --- | --- | --- |
| `macos-15` | `aarch64-apple-darwin` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312923) |
| `macos-15-intel` | `x86_64-apple-darwin` | 1.98.0 | 1.98.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312736) |
| `macos-26` | `aarch64-apple-darwin` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312862) |
| `macos-26-intel` | `x86_64-apple-darwin` | 1.98.0 | 1.98.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312881) |
| `macos-latest` | `aarch64-apple-darwin` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312620) |
| `ubuntu-22.04` | `x86_64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312821) |
| `ubuntu-22.04-arm` | `aarch64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312518) |
| `ubuntu-24.04` | `x86_64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312751) |
| `ubuntu-24.04-arm` | `aarch64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312758) |
| `ubuntu-26.04` | `x86_64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312679) |
| `ubuntu-26.04-arm` | `aarch64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312707) |
| `ubuntu-latest` | `x86_64-unknown-linux-gnu` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312658) |
| `ubuntu-slim` | `x86_64-unknown-linux-gnu` | None | 1.100.1 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312640) |
| `windows-11-arm` | `aarch64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312701) |
| `windows-11-vs2026-arm` | `aarch64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312936) |
| `windows-2022` | `x86_64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312610) |
| `windows-2025` | `x86_64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312406) |
| `windows-2025-vs2026` | `x86_64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312631) |
| `windows-latest` | `x86_64-pc-windows-msvc` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312796) |
| `xcode-27` | `aarch64-apple-darwin` | 1.100.0 | 1.100.0 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312539) |

## Containers and native linkers

Each Linux container started without Rust or a C compiler. Default setup installed Rust 1.100.1 from upstream. After a second setup installed 1.85.1, the tests invoked the named pin through Cargo and reused it. The registered runners used the GitHub Actions runner image and ran without root, added capabilities, or `gpgv`. The registered x64 runner used amd64 emulation on an Arm64 Docker host.

| Environment | x64 | Arm64 |
| --- | --- | --- |
| Ubuntu 22.04 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312308) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312504) |
| Debian 11 slim | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312394) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312664) |
| Debian 12 slim | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312344) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312485) |
| Rocky Linux 9 | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312443) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312312) |
| Alpine 3.24 (musl) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312387) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422311908) |
| Registered Ubuntu 24.04 self-hosted runner | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583137750/job/142422421409) | [Job](https://github.com/setup-rust/test-setup-rust/actions/runs/46583137750/job/142422421837) |

Alpine x64 ran as a GitHub Actions job container. Alpine Arm64 ran the action entrypoint in an unprivileged Docker container on a native GitHub-hosted Arm64 runner. Both also ran `cargo-hack`.

Five additional jobs compiled and ran a program that caught a Rust panic using the supplied native linker. The release signature check verified genuine manifests and rejected modified data. [macos-15](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312251) · [macos-15-intel](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312392) · [Windows GNU](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312219) · [windows-11-arm](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312330) · [windows-2025](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312352) · [Rust release signatures](https://github.com/setup-rust/test-setup-rust/actions/runs/46583108382/job/142422312374)

## Default setup on a provisioned runner

Each job timed 20 pairs in alternating order on the same machine. Each invocation started a fresh Node 24 process and selected pre-installed Rust. A separate warm-up guarded `fetch` and child process creation and allowed only `rustc -vV`. Times below are milliseconds. The paired change is the median of the 20 individual differences. [Before](https://github.com/setup-rust/setup-rust/tree/5b8cd5eb1e2bcaae5493218531c6c14a546cda69) · [After](https://github.com/setup-rust/setup-rust/tree/c293905c7f566d065af9910b8ca4df049180defe) · [Timing run](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961)

| Runner | Before (ms) | After (ms) | Paired change (ms) |
| --- | ---: | ---: | ---: |
| [macos-15-intel](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380641) | 127.64 | 119.30 | -9.04 |
| [macos-15](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380740) | 57.32 | 52.16 | -3.98 |
| [ubuntu-24.04-arm](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380933) | 45.99 | 39.51 | -6.55 |
| [ubuntu-24.04](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380319) | 42.66 | 38.09 | -4.71 |
| [windows-11-arm](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380851) | 214.29 | 187.11 | -17.65 |
| [windows-2025](https://github.com/setup-rust/test-setup-rust/actions/runs/46583125961/job/142422380651) | 78.83 | 72.21 | -5.81 |
| [Registered Linux ARM64](https://github.com/setup-rust/test-setup-rust/actions/runs/46583137750/job/142422421837) | 26.52 | 23.00 | -3.55 |
| [Registered Linux X64](https://github.com/setup-rust/test-setup-rust/actions/runs/46583137750/job/142422421409) | 474.20 | 443.73 | -26.00 |

Across the 120 GitHub-hosted pairs, the median change was -6.08 ms. Registered Linux timings include the runner’s native linker checks. The raw results also give the extra 20 pairs per hosted image run with self-hosted detection enabled. [Raw compatibility results and paired timings](runner-compatibility.json)

## Comparison with dtolnay/rust-toolchain

Each action ran its own default setup and the same two exact-pin cases on six fresh GitHub-hosted runner types. Each reported mean includes one verified job per runner. Timings cover the setup step and exclude checkout, job preparation, compilation and post-job work. For the default case, setup-rust selects the image’s stable compiler and dtolnay checks upstream stable.

| Action | Default (s) | Exact pin matching image (s) | Cold Rust 1.85.1 (s) |
| --- | ---: | ---: | ---: |
| setup-rust | 0.14 | 1.28 | 7.28 |
| dtolnay | 13.04 | 10.04 | 9.26 |

[Individual samples](runner-comparison.csv) · [Comparison run](https://github.com/setup-rust/test-setup-rust/actions/runs/46583292930) · [Earlier repeated measurements and cold install profiles](README.md)
