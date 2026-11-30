"""Extract setup-step measurements and runner inventories from a benchmark run."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import re
from shutil import copyfileobj
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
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


def combined_steps(archive, job):
    # GitHub sometimes returns only a combined job log in the archive.
    filename = job["name"].replace(" / ", " _ ") + ".txt"
    name = next((n for n in archive.namelist() if "/" not in n and n.partition("_")[2] == filename), None)
    lines = step_lines(archive, name)
    start = next((i for i, (_, line) in enumerate(lines)
                  if line == "##[group]Run rustc +stable -vV"), len(lines))
    measure = next((i for i in range(start + 1, len(lines))
                    if re.match(r"^##\[group\]Run [\w.-]+/[\w.-]+@", lines[i][1])), len(lines))
    verify = next((i for i in range(len(lines)-1, measure, -1)
                   if lines[i][1] == "##[group]Run rustc -vV"), len(lines))
    end = next((i for i in range(verify, len(lines)) if lines[i][1] == "Post job cleanup."), len(lines))
    return lines[start:measure], lines[measure:verify], lines[verify:end]


def compiler_version(lines):
    return next((s.removeprefix("rustc ") for _, s in lines if re.match(r"^rustc [0-9]+\.", s)), "")


def extract(run, job, archive):
    action, case, runner, sample = job["name"].split(" / ")
    files = steps(archive, job)
    measure = step_lines(archive, files.get("Measure " + action))
    verify = step_lines(archive, files.get("Check compiler and run a program"))
    before = step_lines(archive, files.get("Record runner and select version"))
    if not (before and measure and verify):
        before, measure, verify = combined_steps(archive, job)
    host, actual = value(before, "host: "), value(verify, "host: ")
    outcome = job["conclusion"]
    if outcome == "cancelled" and measure:
        outcome = "cancelled-during-setup"
    if outcome == "success" and not all((before, measure, verify, host, actual)):
        raise ValueError("Incomplete log for successful job " + str(job["id"]))
    if outcome == "success" and host != actual:
        outcome = "different-host"
    if outcome == "success" and case in ("image-pin", "cold-pin", "warm-pin", "cache-miss") and any(
            "syncing channel updates for" in line for _, line in verify):
        outcome = "installed-during-verification"
    elapsed = (verify[0][0] - measure[0][0]).total_seconds() if measure and verify else None
    source = next((s.rsplit(" · ", 1)[-1] for _, s in measure if s.startswith("✓ Rust ")), "")
    post = next((step_lines(archive, file) for title, file in files.items()
                 if title.startswith("Post ") and action in title and "checkout" not in title), [])
    return dict(run=run, attempt=job["run_attempt"], job=job["id"], action=action,
                action_ref=value(measure, "##[group]Run "),
                case=case, runner=runner, sample=sample,
                result=outcome, seconds=round(elapsed, 4) if elapsed is not None else "",
                post_log_seconds=round((post[-1][0]-post[0][0]).total_seconds(), 4) if post else "",
                image=value(before, "image="), image_rust=compiler_version(before),
                installed=" | ".join(s[11:] for _, s in before if s.startswith("Installed: ")),
                tool_cache_dirs=" | ".join(s for _, s in before if re.match(r"^(?:/|[A-Za-z]:[\\/]).*rust", s, re.I)),
                compiler=compiler_version(verify), image_host=host, compiler_host=actual, source=source)


def download_logs(endpoint, path):
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    token = subprocess.check_output(["gh", "auth", "token", "--hostname", "github.com"], text=True).strip()
    request = Request("https://api.github.com/" + endpoint,
                      headers={"Authorization": "Bearer " + token, "User-Agent": "rust-setup-benchmarks"})
    # Fetch the signed archive URL without forwarding the API credential.
    try:
        with build_opener(NoRedirect).open(request, timeout=30):
            raise ValueError("GitHub did not return a log download URL")
    except HTTPError as error:
        if error.code != 302:
            raise
        location = error.headers["Location"]
    if not location.startswith("https://"):
        raise ValueError("Expected an HTTPS log download URL")
    temp = path.with_suffix(".part")
    with urlopen(location, timeout=90) as source, temp.open("wb") as dest:
        copyfileobj(source, dest)
    with ZipFile(temp) as archive:
        if archive.testzip():
            raise ValueError("Invalid log archive")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("--attempt", type=int, help="Extract only the jobs in this run attempt")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    args = parser.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    base = f"repos/{REPO}/actions/runs/{args.run}"
    archive_name = str(args.run)
    if args.attempt:
        base += f"/attempts/{args.attempt}"
        archive_name += f"-attempt-{args.attempt}"
    path = args.cache_dir / (archive_name + ".zip")
    if not path.exists():
        download_logs(base + "/logs", path)
    started = ""
    if args.attempt and args.attempt > 1:
        started = json.loads(subprocess.check_output(["gh", "api", base]))["run_started_at"]
    jobs = json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp",
                                              base + "/jobs?per_page=50"]))
    with ZipFile(path) as archive:
        rows = [extract(args.run, job, archive) for page in jobs for job in page["jobs"]
                if job["conclusion"] != "skipped" and len(job["name"].split(" / ")) == 4
                and (not started or job["started_at"] >= started)]
    if not rows or any(not r["result"] for r in rows):
        raise ValueError("Expected a completed benchmark run")
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["action"], r["case"], r["runner"], r["sample"])))


if __name__ == "__main__":
    main()
