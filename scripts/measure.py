"""Extract setup-step measurements and runner inventories from a benchmark run."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

REPO = "setup-rust/test-setup-rust"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
STAMP = re.compile(r"^(\d{4}-\d\d-\d\dT[0-9:.]+Z) (.*)")


def step_lines(archive, name):
    if not name:
        return []
    lines = archive.read(name).decode("utf-8-sig", errors="replace").splitlines()
    return [(datetime.fromisoformat(m[1]), ANSI.sub("", m[2]))
            for line in lines if (m := STAMP.match(line))]


def steps(archive, job):
    folder = job["name"].replace(" / ", " _ ") + "/"
    return {name[len(folder):].split("_", 1)[1][:-4]: name
            for name in archive.namelist()
            if name.startswith(folder) and re.match(r"\d+_", name[len(folder):])}


def value(lines, prefix):
    return next((s[len(prefix):] for _, s in lines if s.startswith(prefix)), "")


def extract(run, job, archive):
    action, case, runner, sample = job["name"].split(" / ")
    files = steps(archive, job)
    measure = step_lines(archive, files.get("Measure " + action))
    verify = step_lines(archive, files.get("Check compiler and run a program"))
    before = step_lines(archive, files.get("Record runner and select version"))
    host, actual = value(before, "host: "), value(verify, "host: ")
    outcome = job["conclusion"]
    if outcome == "success" and host != actual:
        outcome = "different-host"
    elapsed = (verify[0][0] - measure[0][0]).total_seconds() if measure and verify else None
    source = next((s.rsplit(" · ", 1)[-1] for _, s in measure if s.startswith("✓ Rust ")), "")
    post = next((step_lines(archive, file) for title, file in files.items()
                 if title.startswith("Post ") and action in title and "checkout" not in title), [])
    return dict(run=run, job=job["id"], action=action, case=case, runner=runner, sample=sample,
                result=outcome, seconds=round(elapsed, 4) if elapsed is not None else "",
                post_log_seconds=round((post[-1][0]-post[0][0]).total_seconds(), 4) if post else "",
                image=value(before, "image="), image_rust=value(before, "rustc "),
                installed=" | ".join(s[11:] for _, s in before if s.startswith("Installed: ")),
                tool_cache_dirs=" | ".join(s for _, s in before if re.match(r"^(?:/|[A-Za-z]:[\\/]).*rust", s, re.I)),
                compiler=value(verify, "rustc "), image_host=host, compiler_host=actual, source=source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    args = parser.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    base = f"repos/{REPO}/actions/runs/{args.run}"
    path = args.cache_dir / f"{args.run}.zip"
    if not path.exists():
        temp = path.with_suffix(".part")
        with temp.open("wb") as dest:
            subprocess.run(["gh", "api", base + "/logs"], stdout=dest, check=True)
        with ZipFile(temp) as archive:
            if archive.testzip():
                raise ValueError("Invalid log archive")
        temp.replace(path)
    jobs = json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp",
                                              base + "/jobs?per_page=100"]))
    with ZipFile(path) as archive:
        rows = [extract(args.run, job, archive) for page in jobs for job in page["jobs"]
                if job["conclusion"] != "skipped" and len(job["name"].split(" / ")) == 4]
    if not rows or any(not r["result"] for r in rows):
        raise ValueError("Expected a completed benchmark run")
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["action"], r["case"], r["runner"], r["sample"])))


if __name__ == "__main__":
    main()
