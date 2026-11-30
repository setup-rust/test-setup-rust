"""Render paired setup times, runner inventories and comparison outcomes."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import mean
import sys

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


def cell(samples):
    return f"{mean(samples):.2f}" if samples else "—"


def main():
    comparison, paired = map(read, sys.argv[1:])
    primary = groups(paired)
    overview = groups([r for r in comparison if r["action"] not in ACTIONS[:2]] + paired)
    print("# Rust setup measurements\n")
    print("Times are wall-clock seconds from the first setup log line to the first verification log line. "
          "Checkout, queueing, post-job uploads and compilation are outside this interval. "
          "Only jobs that passed verification on the image’s native compiler host contribute times.\n")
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
    print("\n## Verification failures\n")
    rows = [r for r in comparison if r["action"] not in ACTIONS[:2]] + paired
    failures = [r for r in rows if r["result"] != "success"]
    if not failures:
        print("All measured jobs compiled and ran the test program on the expected host.\n")
    for r in failures:
        print(f"- {r['action']} / {r['case']} / {r['runner']} / sample {r['sample']} ({r['result']}). [Job log]({link(r)})")
    print("\n[Public-action run](https://github.com/setup-rust/test-setup-rust/actions/runs/" + comparison[0]["run"] +
          ") · [Repeated comparison](https://github.com/setup-rust/test-setup-rust/actions/runs/" + paired[0]["run"] + ")")

if __name__ == "__main__":
    main()
