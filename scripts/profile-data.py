"""Export timing events and paired default runs from a completed workflow."""
import argparse
import csv
import json
from pathlib import Path
import re
from zipfile import ZipFile

from measure import REPO, download_logs, step_lines


def records(archive, run, revision, kind):
    expression = r"\d+_(profile|compare) \(([^)]+)\)\.txt"
    marker = {"profile": "PROFILE ", "default": "PAIR ", "cold": "COLDPAIR "}[kind]
    for name in archive.namelist():
        match = re.fullmatch(expression, name)
        if not match:
            continue
        runner = match[2].split(", ")[0]
        for _, line in step_lines(archive, name):
            if not line.startswith(marker):
                continue
            value = json.loads(line[len(marker):])
            yield {"run": run, "revision": revision, "runner": runner, **value}
            if kind == "profile" and value["event"] == "end":
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["profile", "default", "cold"])
    parser.add_argument("run", type=int)
    parser.add_argument("revision")
    parser.add_argument("--attempt", type=int, default=1)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    path = args.cache_dir / f"{args.run}-attempt-{args.attempt}.zip"
    if not path.exists():
        download_logs(f"repos/{REPO}/actions/runs/{args.run}/attempts/{args.attempt}/logs", path)
    with ZipFile(path) as archive:
        rows = list(records(archive, args.run, args.revision, args.kind))
    if not rows:
        raise ValueError("No timing records found")
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
