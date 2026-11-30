# Rust setup benchmarks

Compare Rust setup actions on fresh GitHub-hosted Linux, macOS, and Windows runners for x64 and Arm64. Each action runs in its own job and installs the default toolchain, a pin matching the runner, or an older exact pin. Each job then compiles and runs a Rust program.

Run the **Benchmark** workflow and select the actions, cases, and independent sample numbers to compare. The workflow records the runner image, resolved release, commit and compiler host. Setup-step durations exclude checkout and compilation. Cache uploads appear as separate post-job steps.

[Benchmark runs](https://github.com/setup-rust/test-setup-rust/actions/workflows/benchmark.yml) · [Setup Rust](https://github.com/setup-rust/setup-rust)
