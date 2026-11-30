"""Render a cold-install comparison from verified benchmark and profiler CSVs."""
import argparse
import csv
from pathlib import Path
from statistics import mean, median

from report import RUNNERS

CASES = ("default", "image-pin", "cold-pin")
ACTIONS = ("v1.0.0", "Parallel install", "dtolnay")


def read(directory, name):
    with (directory / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def seconds(rows, case, runner=None):
    return [float(r["seconds"]) for r in rows if r["case"] == case and r["result"] == "success"
            and (runner is None or runner == r["runner"])]


def cell(values, count=False):
    if not values:
        return "—"
    return f"{mean(values):.2f}" + (f" (n={len(values)})" if count else "")


def profile_times(events, runner):
    rows = [r for r in events if r["runner"] == runner]
    def times(event, name):
        return [int(r["ms"]) for r in rows if r["event"] == event and name(r["name"])]
    action = (max(times("end", lambda n: n == "action")) - min(times("start", lambda n: n == "action"))) / 1000
    archive = times("served", lambda n: ".tar." in n)
    if archive:
        end = max(times("exit", lambda n: n.endswith(" toolchain")))
        return action, (end - max(archive)) / 1000
    tar = lambda n: n in ("tar -xf", "tar.exe -xf")
    starts, finishes = times("spawn", tar), times("exit", tar)
    if len(starts) != 3 or len(finishes) != 3:
        raise ValueError(f"Expected three native component extractions on {runner}")
    return action, (max(finishes) - min(starts)) / 1000


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] + ["---:"] * (len(headers) - 1)) + " |")
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    d = parser.parse_args().directory
    controls, final, peers, misses = (read(d, name + ".csv") for name in ("controls", "final", "peers", "cache-control"))
    baseline = [r for r in controls if r["action"] == "baseline"]
    dtolnay = [r for r in controls if r["action"] == "dtolnay"]
    sources = (baseline, final, dtolnay)
    before, after = (mean(seconds(rows, "cold-pin")) for rows in (baseline, final))
    print("# Cold Rust installs\n")
    print(f"Across six GitHub-hosted runner types, setting up a fresh Rust 1.85.1 toolchain averaged "
          f"**{after:.2f} s** with parallel extraction and **{before:.2f} s** with v1.0.0 "
          f"({100*(before-after)/before:.1f}% less time). Both used the original Rust distribution.\n")
    for label, samples in (("Baseline", baseline), ("Optimized action", final)):
        ref = next(r["action_ref"] for r in samples if r["action_ref"])
        repo, sha = ref.rsplit("@", 1)
        print(f"- {label} [{repo}@{sha[:8]}](https://github.com/{repo}/tree/{sha})")
    print("\n## Setup step timings\n")
    print("Mean seconds from the first setup log line to the first verification log line. Fresh jobs "
          "checked the compiler version and native host, invoked Cargo with the exact pin, and compiled "
          "and ran a program. Checkout, queueing, post-job work and the verification step are outside the timer.\n")
    table(["Action", "Default", "Pin matching image", "Cold 1.85.1"],
          [[name] + [cell(seconds(rows, c), True) for c in CASES] for name, rows in zip(ACTIONS, sources)])
    print(f"Across the 18 cold jobs per action, median times were "
          f"{median(seconds(baseline,'cold-pin')):.2f} s for v1.0.0, "
          f"{median(seconds(final,'cold-pin')):.2f} s for the parallel install and "
          f"{median(seconds(dtolnay,'cold-pin')):.2f} s for dtolnay.\n")
    print("Each action uses its normal stable-version policy for the default case. Both exact-pin cases "
          "request the same compiler version on a given runner. The cold 1.85.1 case disables the action’s archive cache.\n")
    table(["Cold 1.85.1 by runner", *ACTIONS],
          [[host] + [cell(seconds(rows, "cold-pin", host)) for rows in sources] for host in RUNNERS])
    print("### Paired cold installs on Intel macOS and Windows Arm64\n")
    print("These two runners had slower optimized means in the independent-job comparison. "
          "Two additional VMs per runner each ran four alternating pairs. Every install started "
          "with an empty pin, rustup download directory and action cache, and reused the VM’s original stable compiler. "
          "The timer covered the Node action process. Each install downloaded from upstream and compiled and ran a program. "
          "The VM and network path were shared within each pair.\n")
    cold_pairs = read(d, "cold-pairs.csv")
    paired_rows = []
    for host in ("macos-15-intel", "windows-11-arm"):
        samples = [r for r in cold_pairs if r["runner"] == host]
        if {(int(r["replicate"]), int(r["sample"])) for r in samples} != {(i,j) for i in (1,2) for j in range(1,5)}:
            raise ValueError("Incomplete cold pairs for " + host)
        old = [float(r["baseline_s"]) for r in samples]
        new = [float(r["optimized_s"]) for r in samples]
        diffs = [b-a for a,b in zip(old,new)]
        paired_rows.append([host, cell(old), cell(new), f"{median(diffs):+.2f}", f"{sum(v<0 for v in diffs)}/{len(diffs)}"])
    table(["Runner", "v1 mean (s)", "Parallel mean (s)", "Median paired difference (s)", "Parallel faster"], paired_rows)
    print("### With cache lookups enabled\n")
    print("A second cold pin, Rust 1.83.0, exercised normal cache reads. Each successful job required "
          "a distribution download and suppressed post-job uploads so the next sample also saw a miss.\n")
    control_misses = [r for r in misses if r["action"] == "baseline"]
    table(["Cold 1.83.0", "Mean seconds"], [["v1.0.0", cell(seconds(control_misses, "cache-miss"), True)],
                                            ["Parallel install", cell(seconds(final, "cache-miss"), True)]])
    print("## Cold install profiles\n")
    print("One additional instrumented job per revision and runner recorded process, HTTP and archive events, "
          "without warming the image compiler first. The v1 tail runs from the last archive served locally to rustup exit "
          "and includes remaining checksum, extraction and installation work. The parallel extraction interval runs from "
          "the first tar process start to the last tar exit. Downloads and extractions overlap.\n")
    old_trace, new_trace = read(d, "profile-v1.csv"), read(d, "profile-parallel.csv")
    profile = []
    for host in RUNNERS:
        row = [*profile_times(old_trace, host), *profile_times(new_trace, host)]
        profile.append([host] + [f"{x:.2f}" for x in row])
    table(["Runner", "v1 total (s)", "v1 tail (s)", "Parallel total (s)", "Parallel extraction interval (s)"], profile)
    gzip = [r for r in controls if r["action"] == "setup-rust"]
    print(f"A separate trial fetched the larger upstream gzip archives. It averaged {cell(seconds(gzip, 'cold-pin'))} s "
          "for cold 1.85.1. Slow transfers could offset the faster decompression. The parallel installer keeps Rust’s "
          "smaller XZ archives when they are supplied and uses Zstandard when available.\n")
    print("## Default setup on the same VM\n")
    print("Twenty pairs per runner launched each bundled action in a fresh Node 24 process. Execution order alternated. "
          "Both revisions selected the preinstalled compiler during a separate warm-up with fetch disabled. "
          "The last column is the median of individual paired differences. Negative values favor the parallel installer.\n")
    pairs = read(d, "default-pairs.csv")
    pair_rows = []
    for host in RUNNERS:
        sample = [r for r in pairs if r["runner"] == host]
        if sorted(int(r["sample"]) for r in sample) != list(range(1, 21)):
            raise ValueError("Incomplete default pairs for " + host)
        old = [float(r["baseline_ms"]) for r in sample]
        new = [float(r["optimized_ms"]) for r in sample]
        pair_rows.append([host, f"{median(old):.2f}", f"{median(new):.2f}",
                          f"{median(b-a for a,b in zip(old,new)):+.2f}"])
    table(["Runner", "v1 median (ms)", "Parallel median (ms)", "Paired difference (ms)"], pair_rows)
    differences = [float(r["optimized_ms"])-float(r["baseline_ms"]) for r in pairs]
    print(f"Across {len(pairs)} pairs the median change was {median(differences):+.2f} ms. "
          f"The optimized process took longer in {sum(delta>0 for delta in differences)} pairs.\n")
    print("## Other public actions\n")
    print("One job per action, case and runner. Only verified native-host successes contribute to the means. "
          "Actions with extra default tools or Cargo build caching include that work in their setup time.\n")
    table(["Action", "Default", "Pin matching image", "Cold 1.85.1"],
          [[a] + [cell(seconds([r for r in peers if r['action'] == a], c), True) for c in CASES]
           for a in ("actions-rust-lang", "hecrj", "moonrepo")])
    failures = [r for r in peers if r["result"] != "success"]
    for r in failures:
        detail = r["result"]
        if r["compiler_host"] and r["compiler_host"] != r["image_host"]:
            detail += ", selected " + r["compiler_host"] + " on " + r["image_host"]
        print(f"- {r['action']} / {r['case']} / {r['runner']} ({detail}). "
              f"[Job log](https://github.com/setup-rust/test-setup-rust/actions/runs/{r['run']}/job/{r['job']})")
    print("\n## Measurements\n")
    print("Each CSV records its run ID. Benchmark records also include job IDs, action revisions, source, host and image versions. "
          "The controls CSV includes the gzip trial. One unused matching-pin job in that trial was cancelled before it acquired a runner. "
          "All v1.0.0 and dtolnay control samples completed. The cache control uses the v1.0.0 rows.\n")
    for path in sorted(d.glob("*.csv")):
        run = read(d, path.name)[0]["run"]
        print(f"- [{path.name}]({path.name}) · [Workflow run](https://github.com/setup-rust/test-setup-rust/actions/runs/{run})")


if __name__ == "__main__":
    main()
