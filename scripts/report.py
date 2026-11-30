"""Render paired setup times, runner inventories and comparison outcomes."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import mean
import argparse

CASES = ("default", "image-pin", "cold-pin")
RUNNERS = ("ubuntu-24.04", "ubuntu-24.04-arm", "macos-15-intel", "macos-15", "windows-2025", "windows-11-arm")
ACTIONS = ("setup-rust", "dtolnay", "actions-rust-lang", "hecrj", "moonrepo")


def read(path):
    with Path(path).open(newline="") as stream:
        return list(csv.DictReader(stream))


def groups(rows):
    result = defaultdict(list)
    for row in rows:
        if row["result"] == "success" and row["seconds"]:
            result[row["action"], row["case"], row["runner"]].append(float(row["seconds"]))
    return result


def link(row):
    return f"https://github.com/setup-rust/test-setup-rust/actions/runs/{row['run']}/job/{row['job']}"


def run_link(row):
    return f"https://github.com/setup-rust/test-setup-rust/actions/runs/{row['run']}/attempts/{row['attempt']}"


def cell(samples):
    return f"{mean(samples):.2f}" if samples else "—"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison")
    parser.add_argument("paired")
    parser.add_argument("--retry", action="append", default=[])
    parser.add_argument("--consumer")
    parser.add_argument("--seed")
    args = parser.parse_args()
    comparison, paired = map(read, (args.comparison, args.paired))
    originals = (run_link(comparison[0]), run_link(paired[0]))
    retry_runs = []
    def identity(row):
        return tuple(row[k] for k in ("action", "case", "runner", "sample"))
    retries = {}
    for path in args.retry:
        retry_rows = read(path)
        retry_runs.append(run_link(retry_rows[0]))
        for row in retry_rows:
            if row["result"] != "cancelled":
                retries.setdefault(identity(row), row)
    def replace(rows):
        return [retries.get(identity(row), row) if row["result"] == "cancelled" else row for row in rows]
    comparison, paired = replace(comparison), replace(paired)

    primary = groups(paired)
    overview = groups([r for r in comparison if r["action"] not in ACTIONS[:2]] + paired)
    print("# Rust setup measurements\n")
    print("Times are wall-clock seconds from the first setup log line to the first verification log line. "
          "Checkout, queueing, post-job uploads and compilation are outside this interval. "
          "Only jobs that passed verification on the image’s native compiler host contribute times.\n")
    print("The default cases follow each action’s stable-version policy. setup-rust used the image’s stable compiler. "
          "dtolnay checked upstream stable and could install a newer release. Both exact-pin cases requested identical compiler versions per runner.\n")
    print("## Setup Rust and dtolnay\n")
    print("Each cell gives mean seconds for setup-rust / dtolnay on a fresh runner.\n")
    print("| Runner | Default | Pin matching image | Cold 1.85.1 |")
    print("| --- | ---: | ---: | ---: |")
    for runner in RUNNERS:
        print("|", runner, "|", " | ".join(" / ".join(cell(primary[a,c,runner]) for a in ACTIONS[:2]) for c in CASES), "|")
    print("\n## Public actions\n")
    print("Each cell gives mean seconds across successful native jobs and the sample count. "
          "The first two actions have repeated measurements. The other three have one sample per runner and case. "
          "Host failures can change the mix of runners in an average.\n")
    print("| Action | Default | Pin matching image | Cold 1.85.1 |")
    print("| --- | ---: | ---: | ---: |")
    for a in ACTIONS:
        values = [[x for runner in RUNNERS for x in overview[a,c,runner]] for c in CASES]
        print("|", a, "|", " | ".join(f"{cell(v)} (n={len(v)})" for v in values), "|")
    print("\n## Runner toolchains\n")
    print("These are rustup installations observed before setup. Jobs using the same label can receive different image revisions during a rollout.\n")
    print("| Runner | Image revision | Installed toolchain and compiler |")
    print("| --- | --- | --- |")
    inventory = {(r["runner"],r["image"],r["installed"]) for r in paired if r["installed"]}
    for runner, image, installed in sorted(inventory):
        print("|", runner, "|", image, "|", installed.replace(" | ", "<br>"), "|")
    observed = [r for r in paired if r["result"] == "success"]
    if observed and not any(r["tool_cache_dirs"] for r in observed):
        print("\nThe inventory found no Rust-named directory at the top of `RUNNER_TOOL_CACHE` on these jobs.")
    if args.consumer:
        consumer = read(args.consumer)
        print("\n## Public v1 cache restore\n")
        print("Fresh jobs requested Rust 1.85.1 after priming the repository cache. The source is the action’s recorded output.\n")
        seeds = {r["runner"]: r for r in read(args.seed)} if args.seed else {}
        print("| Runner | Seed seconds | v1 source | v1 seconds | Result |")
        print("| --- | ---: | --- | ---: | --- |")
        for row in consumer:
            seconds = f"{float(row['seconds']):.2f}" if row["seconds"] else "—"
            seed = seeds.get(row["runner"])
            first = f"[{float(seed['seconds']):.2f}]({link(seed)})" if seed and seed["seconds"] else "—"
            print(f"| {row['runner']} | {first} | {row['source']} | {seconds} | [{row['result']}]({link(row)}) |")
    print("\n## Measured revisions\n")
    rows = [r for r in comparison if r["action"] not in ACTIONS[:2]] + paired
    for ref in sorted({r["action_ref"] for r in rows if "@" in r["action_ref"]}):
        repo, sha = ref.rsplit("@", 1)
        print(f"- {repo} at [`{sha[:8]}`](https://github.com/{repo}/tree/{sha})")
    print()
    print("## Verification failures\n")
    failures = [r for r in rows if r["result"] != "success"]
    if not failures:
        print("All measured jobs compiled and ran the test program on the expected host.\n")
    for r in failures:
        detail = r["result"]
        if detail == "different-host":
            detail += f", selected `{r['compiler_host']}` on `{r['image_host']}`"
        print(f"- {r['action']} / {r['case']} / {r['runner']} / sample {r['sample']} ({detail}). [Job log]({link(r)})")
    print(f"\n[Public-action run]({originals[0]}) · [Repeated comparison]({originals[1]})")

    if retry_runs:
        print("\n" + " · ".join(f"[Capacity retry {i}]({run})"
                               for i, run in enumerate(retry_runs, 1)))
    files = [args.comparison, args.paired, *args.retry, args.consumer, args.seed]
    print("\nRaw measurements are available in " + ", ".join(f"[{Path(p).name}]({Path(p).name})" for p in files if p) + ".")

    if retries:
        print("\nA repeat supplies the sample only when GitHub cancelled the original job before measurement. "
              "Original and repeat records are included in the CSV files.")

if __name__ == "__main__":
    main()
