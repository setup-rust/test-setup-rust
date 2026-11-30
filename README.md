# Rust setup benchmarks

Compare the time to a usable Rust compiler on fresh GitHub-hosted runners. Each job uses one setup action, records the image’s native host and compiler, then compiles and runs a Rust program. Exact-pin jobs also invoke `cargo +<version>`. The six runner labels cover x64 and Arm64 on Ubuntu, macOS and Windows.

## What the cases measure

| Case | Request | What affects the timing |
| --- | --- | --- |
| `default` | The action’s normal stable setup | Some actions check for a new release. setup-rust uses the image’s stable release. |
| `image-pin` | The exact patch already installed under the stable name | The action must make the named pin usable through rustup. |
| `cold-pin` | Rust 1.85.1 on a fresh runner | In the repeated comparison, setup-rust’s remote archive cache is disabled for this case. The job includes installation and verification of the distribution. |
| `warm-pin` | Rust 1.85.1 with remote caching enabled | The `source` column identifies actual cache hits. A first run can seed the cache. |
| `latest` | Resolve current upstream stable | Use this to compare workflows that need a newly released patch immediately. |

The timer starts at the setup step’s first log line and stops at the verification step’s first log line. Queue time, action download during job preparation, checkout, inventory collection, compilation and post-job cache uploads are outside the interval. Every measured action gets the same runner preflight. The raw records include image revisions, compiler versions, job IDs and the observed compiler host.

## Actions compared

| Action | Behavior relevant to the comparison |
| --- | --- |
| [setup-rust/setup-rust](https://github.com/setup-rust/setup-rust) | Selects the preinstalled stable toolchain by default. Exact pins can reuse a matching compiler. Cold installs verify the Rust release signature and distribution checksums. |
| [dtolnay/rust-toolchain](https://github.com/dtolnay/rust-toolchain) | Uses rustup’s minimal profile and checks the requested toolchain. A stable request can install a newer release than the image contains. |
| [actions-rust-lang/setup-rust-toolchain](https://github.com/actions-rust-lang/setup-rust-toolchain) | Enables Cargo build caching and sets a warnings policy by default. Its measured setup includes that configuration. |
| [hecrj/setup-rust-action](https://github.com/hecrj/setup-rust-action) | Requests rustup’s default profile, which includes more components than minimal. The comparison checks which Windows host its defaults select. |
| [moonrepo/setup-rust](https://github.com/moonrepo/setup-rust) | Configures Cargo registry and build caching by default and supports installing additional binaries. No optional binaries are requested here. |

## Reproduce a comparison

Open the [Benchmark workflow](https://github.com/setup-rust/test-setup-rust/actions/workflows/benchmark.yml) and choose actions, runner labels, cases and sample numbers. The workflow pins compared actions by commit. Select `v1` to exercise the public release tag as a consumer. Extract the completed run with the GitHub CLI and Python 3.11 or later.

```sh
python3 scripts/measure.py RUN_ID --cache-dir /tmp/rust-benchmark-logs --output samples.csv
```

The extractor downloads one log archive per run and uses the GitHub job records for conclusions. For the combined tables, supply the public-actions CSV followed by the repeated setup-rust/dtolnay CSV.

```sh
python3 scripts/report.py public-actions.csv repeated.csv
```

## License

[MIT](LICENSE)
