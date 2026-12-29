#!/usr/bin/env python3
"""Count the GitHub Actions minutes of a repository, per job, event and operating system. Reads only.

Usage: python measure_minutes.py [--repo OWNER/NAME] [--days 30] [--rate OS=DOLLARS ...] [--docs-only]
       python measure_minutes.py [--repo OWNER/NAME] --run ID [--run ID ...]

--repo       default: the repository of the current folder
--days       runs created in the last so many days (default 30)
--run        measure only these runs, to compare one before and one after a change
--rate       price per minute, such as linux=0.006. Look it up in GitHub's documentation. Without it: no dollars
--docs-only  also estimate what runs cost that changed only documentation (one or two extra calls per commit)
--docs       regular expression for a documentation file (default: Markdown, reStructuredText and docs/)
--workers    simultaneous calls (default 12)
--json       print the figures as JSON instead of tables

Minutes are calculated the way GitHub bills: every job rounded up to a whole minute, all attempts included.
The last line says COMPLETE or INCOMPLETE. Exit code 0: complete, 3: something is missing, so the total is too low,
1: nothing could be measured, 2: wrong arguments.
Needs the GitHub CLI (gh), signed in. Python 3.9 or newer, standard library only.
"""
import argparse
import json
import math
import re
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

MAX_RESULTS = 1000      # GitHub returns no more runs than this for one search
HOSTED_GROUP = "GitHub Actions"
FREE_PATHS = ("dynamic/dependabot", "dynamic/pages")
DOCS = r"(^|/)docs/|\.(md|mdx|rst)$"


class ApiError(Exception):
    pass


def gh_api(path, tries=3):
    """One GET through the GitHub CLI. The method is fixed: this script can't change anything."""
    for attempt in range(tries):
        try:
            done = subprocess.run(["gh", "api", "--method", "GET", path], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=60)
            if done.returncode == 0:
                return json.loads(done.stdout)
            error = done.stderr.strip() or f"gh stopped with exit code {done.returncode}"
        except subprocess.TimeoutExpired:
            error = "no answer within 60 seconds"
        except ValueError:
            error = "the answer is not JSON"
        except OSError as e:
            raise ApiError(f"can't start gh: {e}")
        if re.search(r"HTTP 4(?!29)\d\d", error):       # trying again doesn't help
            break
        if attempt < tries - 1:
            time.sleep(2 ** attempt)
    raise ApiError(error.splitlines()[-1])


def pages(api, path, key):
    """All items of a list. Raises if GitHub announced more items than it returned."""
    items, page, sep = [], 1, "&" if "?" in path else "?"
    while True:
        answer = api(f"{path}{sep}per_page=100&page={page}")
        batch = answer[key] if key else answer
        items += batch
        if len(batch) < 100:
            break
        page += 1
    if key and len(items) < answer.get("total_count", 0):
        raise ApiError(f"{len(items)} of {answer['total_count']} items returned")
    return items


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def list_runs(api, repo, start, end):
    """Runs created in a period. Halves the period as long as it holds more than GitHub returns."""
    path = f"repos/{repo}/actions/runs?created={stamp(start)}..{stamp(end)}"
    total = api(f"{path}&per_page=1")["total_count"]
    if total == 0:
        return []
    if total >= MAX_RESULTS and end - start > timedelta(minutes=2):
        middle = (start + (end - start) / 2).replace(microsecond=0)
        both = list_runs(api, repo, start, middle) + list_runs(api, repo, middle, end)
        return list({run["id"]: run for run in both}.values())
    return pages(api, path, "workflow_runs")


def system_of(job):
    """The kind of runner, which decides the price."""
    labels = [str(label).lower() for label in job.get("labels") or []]
    text = " ".join(labels)
    group = job.get("runner_group_name") or ""
    if "self-hosted" in labels or group == "Default":       # a just-in-time runner may lack the label
        return "self-hosted"
    if group and group != HOSTED_GROUP:
        return "own or larger runner"
    if "ubuntu-slim" in labels:
        return "linux-slim"
    for name, words in (("windows", ("windows",)), ("macos", ("macos",)), ("linux", ("ubuntu", "linux"))):
        if any(word in text for word in words):
            return name + ("-arm" if name != "macos" and re.search(r"\barm(64)?\b", text) else "")
    return "unknown"


def executed(jobs):
    """Jobs that occupied a runner, each once. After "re-run failed jobs" GitHub lists the jobs that did not run
    again under the new attempt too, with the old times."""
    seen = {}
    for job in jobs:
        if not job.get("runner_id") and not job.get("runner_name"):
            continue        # skipped, or cancelled while it waited
        key = (job["name"], job.get("started_at"), job.get("completed_at"), job.get("runner_name"))
        if key not in seen or job.get("run_attempt", 1) < seen[key].get("run_attempt", 1):
            seen[key] = job
    return list(seen.values())


def workflow_of(run):
    """GitHub's own runs (Dependabot, Pages) have another name every time; their path is the same."""
    path = run.get("path") or "?"
    return path if path.startswith("dynamic/") else run.get("name") or path


def billed(seconds):
    return max(1, math.ceil(seconds / 60))


def rows_of(run, jobs):
    """One row per job that ran, and the number of jobs that are still running."""
    rows, unfinished = [], 0
    path = run.get("path") or ""
    for job in executed(jobs):
        start, end = parse(job.get("started_at")), parse(job.get("completed_at"))
        if not end or not start:
            unfinished += 1
            continue
        seconds = max(0.0, (end - start).total_seconds())
        rows.append({"run": run["id"], "sha": run.get("head_sha"), "workflow": workflow_of(run),
                     "job": job["name"], "event": run["event"], "branch": run.get("head_branch"),
                     "system": system_of(job), "attempt": job.get("run_attempt", 1), "start": start, "end": end,
                     "seconds": seconds, "minutes": billed(seconds), "result": job.get("conclusion"),
                     "free": path.startswith(FREE_PATHS)})
    return rows, unfinished


def superseded(runs, rows):
    """Minutes that pull request runs still used after a newer run of the same workflow and branch had started."""
    newer = {}
    groups = defaultdict(list)
    for run in runs:
        if run["event"] == "pull_request":
            groups[run.get("workflow_id"), run.get("head_branch"),
                   (run.get("head_repository") or {}).get("full_name")].append(run)
    for group in groups.values():
        group.sort(key=lambda r: (r["created_at"], r["id"]))
        for run, following in zip(group, group[1:]):
            newer[run["id"]] = parse(following["created_at"])
    saved = 0
    for row in rows:
        moment = newer.get(row["run"])
        if moment and row["attempt"] == 1 and not row["free"] and row["end"] > moment:
            used = (moment - row["start"]).total_seconds()
            saved += row["minutes"] - (billed(used) if used > 0 else 0)
    return saved


def changed_files(api, repo, run):
    """The files behind a run, or None if that can't be found out."""
    sha = run["head_sha"]
    if run["event"] == "push":
        files = pages_of_commit(api, f"repos/{repo}/commits/{sha}")
    else:
        pulls = [p for p in api(f"repos/{repo}/commits/{sha}/pulls") if p["head"]["ref"] == run.get("head_branch")]
        if not pulls:
            return None
        files = pages(api, f"repos/{repo}/pulls/{pulls[0]['number']}/files", None)
    names = [f["filename"] for f in files] + [f["previous_filename"] for f in files if f.get("previous_filename")]
    return names or None


def pages_of_commit(api, path):
    files, page = [], 1
    while True:
        batch = api(f"{path}?per_page=100&page={page}").get("files") or []
        files += batch
        if len(batch) < 100:
            return files
        page += 1


def required_checks(api, repo, branch):
    """Names of required checks, or why they can't be read. "None" and "can't tell" are different answers."""
    names, notes = set(), []
    try:
        for rule in api(f"repos/{repo}/rules/branches/{branch}"):
            if rule["type"] == "required_status_checks":
                names |= {c["context"] for c in rule["parameters"]["required_status_checks"]}
    except ApiError as e:
        notes.append(f"rulesets: {e}")
    try:
        checks = api(f"repos/{repo}/branches/{branch}/protection").get("required_status_checks") or {}
        names |= set(checks.get("contexts") or []) | {c["context"] for c in checks.get("checks") or []}
    except ApiError as e:
        if "Branch not protected" not in str(e):
            notes.append(f"branch protection: {e}")
    return sorted(names), notes


def together(items, work, workers):
    """Do the work on every item at once. Returns (item, result, error) in the order of the items."""
    def attempt(item):
        try:
            return item, work(item), None
        except (ApiError, KeyError, TypeError, ValueError) as e:
            return item, None, f"{type(e).__name__}: {e}"
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(attempt, items))


def measure(api, repo, days=30, run_ids=(), docs=None, workers=12, now=None):
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    info = api(f"repos/{repo}")
    missing = []
    if run_ids:
        runs = [api(f"repos/{repo}/actions/runs/{run_id}") for run_id in run_ids]
    else:
        runs = list_runs(api, repo, now - timedelta(days=days), now)
    rows, unfinished = [], 0
    for run, jobs, error in together(
            runs, lambda r: pages(api, f"repos/{repo}/actions/runs/{r['id']}/jobs?filter=all", "jobs"), workers):
        if error:
            missing.append(f"jobs of run {run['id']}: {error}")
            continue
        found, busy = rows_of(run, jobs)
        rows += found
        unfinished += busy
        attempts = {job.get("run_attempt", 1) for job in jobs}
        lost = set(range(1, run.get("run_attempt", 1) + 1)) - attempts
        if lost:
            missing.append(f"run {run['id']}: no jobs for attempt {', '.join(map(str, sorted(lost)))}")
    if unfinished:
        missing.append(f"{unfinished} jobs are still running")
    checks, notes = required_checks(api, repo, info["default_branch"])
    result = {"repo": info["full_name"], "private": info["private"], "default_branch": info["default_branch"],
              "from": None if run_ids else stamp(now - timedelta(days=days)), "to": stamp(now), "runs": runs,
              "rows": rows, "missing": missing, "required_checks": checks, "required_checks_notes": notes,
              "superseded": None if run_ids else superseded(runs, rows), "docs_only": None}
    if docs:
        pattern = re.compile(docs)
        first = {}
        for run in runs:
            if run["event"] in ("push", "pull_request"):
                first.setdefault((run["head_sha"], run["event"], run.get("head_branch")), run)
        only, unknown = set(), 0
        for run, files, error in together(first.values(), lambda r: changed_files(api, repo, r), workers):
            if error or files is None:
                unknown += 1
            elif all(pattern.search(name) for name in files):
                only.add((run["head_sha"], run["event"], run.get("head_branch")))
        ids = {r["id"] for r in runs if (r["head_sha"], r["event"], r.get("head_branch")) in only}
        per_job = defaultdict(lambda: defaultdict(int))
        for row in rows:
            if row["run"] in ids and not row["free"] and row["system"] != "self-hosted":
                per_job[row["job"]][row["event"]] += row["minutes"]
        result["docs_only"] = {"runs": len(ids), "commits_not_judged": unknown, "jobs": per_job,
                               "minutes": sum(sum(events.values()) for events in per_job.values())}
    return result


def summary(m, rates):
    """The figures that the proposal needs, without the raw answers."""
    def add_up(rows, *fields):
        total = defaultdict(lambda: [0, 0.0, 0])
        for row in rows:
            entry = total[tuple(row[f] for f in fields)]
            entry[0] += row["minutes"]
            entry[1] += row["seconds"] / 60
            entry[2] += 1
        return total

    paid = [r for r in m["rows"] if not r["free"] and r["system"] != "self-hosted"]
    jobs = []
    events = sorted({r["event"] for r in paid})
    per_event = add_up(paid, "workflow", "job", "system", "event")
    for key, (minutes, real, count) in sorted(add_up(paid, "workflow", "job", "system").items(),
                                              key=lambda item: (-item[1][0], item[0])):
        jobs.append({"workflow": key[0], "job": key[1], "system": key[2], "minutes": minutes, "times": count,
                     "average": round(real / count, 1), "rounding": round(minutes - real, 1),
                     "events": {e: per_event[(*key, e)][0] for e in events if (*key, e) in per_event}})
    run_counts = defaultdict(int)
    for run in m["runs"]:
        run_counts[workflow_of(run), run["event"]] += 1
    systems = {}
    for (system,), (minutes, _, count) in sorted(add_up(paid, "system").items()):
        systems[system] = {"minutes": minutes, "jobs": count,
                           "dollars": round(minutes * rates[system], 2) if system in rates else None}
    return {"repo": m["repo"], "private": m["private"], "default_branch": m["default_branch"],
            "from": m["from"], "to": m["to"], "first_run": min((r["created_at"] for r in m["runs"]), default=None),
            "minutes": sum(r["minutes"] for r in paid), "systems": systems,
            "events": {e: sum(r["minutes"] for r in paid if r["event"] == e) for e in events},
            "jobs": jobs,
            "runs": [{"workflow": w, "event": e, "runs": n} for (w, e), n in
                     sorted(run_counts.items(), key=lambda item: (-item[1], item[0]))],
            "repeated_attempts": sum(r["minutes"] for r in paid if r["attempt"] > 1),
            "superseded": m["superseded"], "docs_only": m["docs_only"],
            "free": sum(r["minutes"] for r in m["rows"] if r["free"]),
            "self_hosted": sum(r["minutes"] for r in m["rows"] if r["system"] == "self-hosted"),
            "required_checks": m["required_checks"], "required_checks_notes": m["required_checks_notes"],
            "missing": m["missing"], "complete": not m["missing"]}


def table(head, rows):
    def cell(value):
        return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows])


def report(s):
    period = f"{s['from'][:10]} to {s['to'][:10]}" if s["from"] else "the given runs"
    out = [f"# {s['repo']}: {s['minutes']} minutes, {period}", ""]
    out.append("Private repository." if s["private"] else
               "PUBLIC repository: standard GitHub runners are free here, and a runner of your own is unsafe.")
    if s["from"] and s["first_run"] and parse(s["first_run"]) - parse(s["from"]) > timedelta(days=2):
        out.append(f"The first run is from {s['first_run'][:10]}: this is not a full period.")
    if s["required_checks"]:
        out.append(f"Required checks on {s['default_branch']}: {', '.join(s['required_checks'])}")
    elif not s["required_checks_notes"]:
        out.append(f"Required checks on {s['default_branch']}: none")
    out += [f"Required checks, not readable: {note}" for note in s["required_checks_notes"]]
    if s["systems"]:
        out += ["", table(["runner", "minutes", "jobs", "dollars"],
                          [(k, v["minutes"], v["jobs"], v["dollars"]) for k, v in s["systems"].items()])]
    events = list(s["events"])
    if s["jobs"]:
        out += ["", table(["workflow", "job", "runner", "minutes", *events, "times", "average", "lost to rounding"],
                          [(j["workflow"], j["job"], j["system"], j["minutes"],
                            *[j["events"].get(e, 0) for e in events], j["times"], j["average"], j["rounding"])
                           for j in s["jobs"]]
                          + [("total", "", "", s["minutes"], *s["events"].values(), sum(j["times"] for j in s["jobs"]),
                              "", round(sum(j["rounding"] for j in s["jobs"]), 1))])]
    out += ["", table(["workflow", "event", "runs"], [(r["workflow"], r["event"], r["runs"]) for r in s["runs"]]), ""]
    out.append(f"In repeated attempts: {s['repeated_attempts']} minutes (included above)")
    if s["superseded"] is not None:
        out.append(f"Used by pull request runs after a newer run had started: {s['superseded']} minutes (estimate)")
    if s["docs_only"]:
        d = s["docs_only"]
        out.append(f"Runs with only documentation: {d['minutes']} minutes in {d['runs']} runs (estimate; "
                   f"{d['commits_not_judged']} commits could not be judged)")
        for job, per_event in sorted(d["jobs"].items(), key=lambda item: -sum(item[1].values())):
            out.append(f"  {job}: " + ", ".join(f"{e} {n}" for e, n in sorted(per_event.items())))
    out.append(f"Not counted above: {s['free']} free minutes (Dependabot, Pages), {s['self_hosted']} on self-hosted")
    out += ["", *[f"missing: {line}" for line in s["missing"]]]
    out.append("COMPLETE" if s["complete"] else "INCOMPLETE: the total is too low")
    return "\n".join(out)


def rate(text):
    name, _, price = text.partition("=")
    try:
        return name, float(price)
    except ValueError:
        raise argparse.ArgumentTypeError(f"write it as linux=0.006, not {text}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--run", type=int, action="append", default=[])
    ap.add_argument("--rate", type=rate, action="append", default=[])
    ap.add_argument("--docs-only", action="store_true")
    ap.add_argument("--docs", default=DOCS)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.days < 1 or args.workers < 1:
        ap.error("--days and --workers must be at least 1")
    if args.repo and not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        ap.error("--repo must look like OWNER/NAME")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        repo = args.repo or gh_api("repos/{owner}/{repo}")["full_name"]     # gh fills in the current folder
        found = measure(gh_api, repo, args.days, args.run, args.docs if args.docs_only else None, args.workers)
    except ApiError as e:
        print(f"nothing measured: {e}", file=sys.stderr)
        return 1
    figures = summary(found, dict(args.rate))
    print(json.dumps(figures, ensure_ascii=False) if args.json else report(figures))
    return 0 if figures["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())
