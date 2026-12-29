"""Checks that measure_minutes.py counts the way GitHub bills, and never calls an incomplete count complete.
Standard library only, no network."""
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

SCRIPT = (Path(__file__).resolve().parents[1] / "fullstack-skills" / "skills" / "reduce-ci-minutes" / "scripts"
          / "measure_minutes.py")
spec = importlib.util.spec_from_file_location("measure_minutes", SCRIPT)
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

NOW = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)


def at(minute, second=0):
    return mm.stamp(datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc) + timedelta(minutes=minute, seconds=second))


def job(name, start, end, attempt=1, labels=("ubuntu-latest",), runner=1, group="GitHub Actions", **more):
    return {"name": name, "started_at": start, "completed_at": end, "run_attempt": attempt, "labels": list(labels),
            "runner_id": runner, "runner_name": f"{group} {runner}" if runner else None, "runner_group_name": group,
            "conclusion": "success", **more}


def run(number, event="push", created=0, attempt=1, branch="main", path=".github/workflows/ci.yml", name="CI"):
    return {"id": number, "event": event, "created_at": at(created), "run_attempt": attempt, "head_branch": branch,
            "head_sha": f"sha{number}", "path": path, "name": name, "workflow_id": 7,
            "head_repository": {"full_name": "o/r"}}


class FakeApi:
    """Answers like GitHub, including pages, the created filter and its limit of 1,000 results."""
    def __init__(self, runs, jobs, private=True, extra=None):
        self.runs, self.jobs, self.private, self.extra, self.calls = runs, jobs, private, extra or {}, []

    def __call__(self, path):
        self.calls.append(path)
        base, _, query = path.partition("?")
        args = dict(part.split("=", 1) for part in query.split("&") if part)
        size, page = int(args.get("per_page", 30)), int(args.get("page", 1))
        if base in self.extra:
            answer = self.extra[base]
            if isinstance(answer, Exception):
                raise answer
            return answer[(page - 1) * size:page * size] if isinstance(answer, list) else answer
        if base == "repos/o/r":
            return {"full_name": "o/r", "private": self.private, "default_branch": "main"}
        if base == "repos/o/r/actions/runs":
            start, end = args["created"].split("..")
            hits = [r for r in self.runs if start <= r["created_at"] <= end]
            return {"total_count": len(hits), "workflow_runs": hits[:1000][(page - 1) * size:page * size]}
        m = re.fullmatch(r"repos/o/r/actions/runs/(\d+)(/jobs)?", base)
        if m and m.group(2):
            assert args["filter"] == "all"
            jobs = self.jobs[int(m.group(1))]
            if isinstance(jobs, Exception):
                raise jobs
            return {"total_count": len(jobs), "jobs": jobs[(page - 1) * size:page * size]}
        if m:
            return next(r for r in self.runs if r["id"] == int(m.group(1)))
        if base == "repos/o/r/rules/branches/main":
            return []
        if base == "repos/o/r/branches/main/protection":
            raise mm.ApiError("gh: Branch not protected (HTTP 404)")
        raise AssertionError(f"unexpected call {path}")


def figures(runs, jobs, rates=None, private=True, extra=None, **options):
    return mm.summary(mm.measure(FakeApi(runs, jobs, private, extra), "o/r", now=NOW, **options), rates or {})


class Counting(unittest.TestCase):
    def test_every_job_is_rounded_up_to_a_minute(self):
        s = figures([run(1)], {1: [job("a", at(0), at(0, 5)), job("b", at(0), at(1)), job("c", at(0), at(1, 1))]})
        self.assertEqual(s["minutes"], 1 + 1 + 2)
        self.assertTrue(s["complete"])

    def test_older_attempts_count_and_copied_jobs_do_not(self):
        """After "re-run failed jobs" GitHub lists the jobs that passed again, with their old times."""
        s = figures([run(1, attempt=2)], {1: [
            job("test", at(0), at(5)), job("lint", at(0), at(2), runner=2),
            job("test", at(9), at(13), attempt=2, runner=3), job("lint", at(0), at(2), attempt=2, runner=2)]})
        self.assertEqual((s["minutes"], s["repeated_attempts"]), (5 + 2 + 4, 4))
        self.assertTrue(s["complete"])

    def test_jobs_that_never_got_a_runner_cost_nothing(self):
        s = figures([run(1)], {1: [job("a", at(0), at(0), runner=0, group=None, conclusion="skipped")]})
        self.assertEqual(s["minutes"], 0)

    def test_per_event_system_and_dollars(self):
        s = figures([run(1), run(2, "pull_request", branch="x")],
                    {1: [job("a", at(0), at(10))], 2: [job("a", at(0), at(3), labels=["windows-latest"])]},
                    {"linux": 0.006})
        self.assertEqual(s["events"], {"pull_request": 3, "push": 10})
        self.assertEqual(s["systems"]["linux"]["dollars"], 0.06)
        self.assertIsNone(s["systems"]["windows"]["dollars"], "no price given means no price shown")

    def test_free_and_self_hosted_jobs_are_kept_apart(self):
        runs = [run(1, "dynamic", path="dynamic/dependabot/dependabot-updates", name="npm - Update #1"), run(2)]
        s = figures(runs, {1: [job("Dependabot", at(0), at(4))],
                           2: [job("a", at(0), at(6), labels=["self-hosted", "x"], group="Default")]})
        self.assertEqual((s["minutes"], s["free"], s["self_hosted"]), (0, 4, 6))
        self.assertIn("dynamic/dependabot/dependabot-updates", [r["workflow"] for r in s["runs"]])

    def test_systems(self):
        for labels, group, expected in ((["ubuntu-26.04"], "GitHub Actions", "linux"),
                                        (["ubuntu-24.04-arm"], "GitHub Actions", "linux-arm"),
                                        (["ubuntu-slim"], "GitHub Actions", "linux-slim"),
                                        (["windows-2025"], "GitHub Actions", "windows"),
                                        (["macos-15"], "GitHub Actions", "macos"),
                                        (["ci-local"], "Default", "self-hosted"),
                                        (["ci-local"], "Team", "own or larger runner"),
                                        (["odd"], "GitHub Actions", "unknown")):
            with self.subTest(labels):
                self.assertEqual(mm.system_of({"labels": labels, "runner_group_name": group}), expected)

    def test_more_runs_than_github_returns_for_one_search(self):
        runs = [run(n, created=n) for n in range(1, 2501)]
        for r in runs:
            r["created_at"] = mm.stamp(NOW - timedelta(minutes=10 * r["id"]))
        found = mm.list_runs(FakeApi(runs, {}), "o/r", NOW - timedelta(days=30), NOW)
        self.assertEqual({r["id"] for r in found}, {r["id"] for r in runs})
        self.assertEqual(len(found), 2500)

    def test_only_the_given_runs(self):
        s = figures([run(1), run(2)], {1: [job("a", at(0), at(3))], 2: [job("a", at(0), at(2))]}, run_ids=[2])
        self.assertEqual((s["minutes"], s["superseded"]), (2, None))

    def test_minutes_after_a_newer_run_started(self):
        runs = [run(1, "pull_request", 0, branch="x"), run(2, "pull_request", 4, branch="x"),
                run(3, "pull_request", 4, branch="y")]
        jobs = {1: [job("a", at(0), at(10)), job("late", at(6), at(8), runner=2)],
                2: [job("a", at(4), at(14))], 3: [job("a", at(4), at(14))]}
        self.assertEqual(figures(runs, jobs)["superseded"], 6 + 2)

    def test_documentation_only(self):
        runs = [run(1), run(2, "pull_request", branch="x"), run(3)]
        jobs = {n: [job("a", at(0), at(n))] for n in (1, 2, 3)}
        extra = {"repos/o/r/commits/sha1": {"files": [{"filename": "docs/a.png"}, {"filename": "README.md"}]},
                 "repos/o/r/commits/sha2/pulls": [{"number": 9, "head": {"ref": "x"}}],
                 "repos/o/r/pulls/9/files": [{"filename": "b.md", "previous_filename": "b.py"}],
                 "repos/o/r/commits/sha3": mm.ApiError("gone")}
        docs = figures(runs, jobs, extra=extra, docs=mm.DOCS)["docs_only"]
        self.assertEqual((docs["runs"], docs["minutes"], docs["commits_not_judged"]), (1, 1, 1))
        self.assertEqual(docs["jobs"], {"a": {"push": 1}})


class Honest(unittest.TestCase):
    def test_what_is_missing_is_reported(self):
        cases = {"jobs can't be read": ([run(1)], {1: mm.ApiError("gh: HTTP 502")}),
                 "an older attempt is gone": ([run(1, attempt=2)], {1: [job("a", at(0), at(1), attempt=2)]}),
                 "a job is still running": ([run(1)], {1: [job("a", at(0), None)]})}
        for what, (runs, jobs) in cases.items():
            with self.subTest(what):
                s = figures(runs, jobs)
                self.assertFalse(s["complete"])
                self.assertTrue(mm.report(s).endswith("INCOMPLETE: the total is too low"))

    def test_an_answer_shorter_than_announced_is_an_error(self):
        with self.assertRaises(mm.ApiError):
            mm.pages(lambda path: {"total_count": 5, "jobs": [1, 2]}, "x", "jobs")

    def test_required_checks_none_is_not_the_same_as_unreadable(self):
        self.assertIn("Required checks on main: none", mm.report(figures([], {})))
        hidden = mm.ApiError("gh: Upgrade to GitHub Pro (HTTP 403)")
        text = mm.report(figures([], {}, extra={"repos/o/r/rules/branches/main": hidden,
                                                "repos/o/r/branches/main/protection": hidden}))
        self.assertNotIn("Required checks on main: none", text)
        self.assertIn("not readable: rulesets: gh: Upgrade to GitHub Pro", text)

    def test_required_checks_from_both_places(self):
        rule = {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "a"}]}}
        s = figures([], {}, extra={"repos/o/r/rules/branches/main": [rule], "repos/o/r/branches/main/protection":
                                   {"required_status_checks": {"contexts": ["b"], "checks": [{"context": "b"}]}}})
        self.assertEqual(s["required_checks"], ["a", "b"])

    def test_a_public_repo_gets_a_warning(self):
        self.assertIn("PUBLIC repository", mm.report(figures([], {}, private=False)))

    def test_a_short_history_is_mentioned(self):
        self.assertIn("The first run is from 2026-06-20", mm.report(figures([run(1)], {1: []})))


class ReadOnly(unittest.TestCase):
    def test_every_call_is_a_get(self):
        done = subprocess.CompletedProcess([], 0, json.dumps({"ok": 1}), "")
        with mock.patch.object(mm.subprocess, "run", return_value=done) as call:
            self.assertEqual(mm.gh_api("repos/o/r"), {"ok": 1})
        self.assertEqual(call.call_args.args[0], ["gh", "api", "--method", "GET", "repos/o/r"])
        self.assertEqual(SCRIPT.read_text(encoding="utf-8").count("subprocess.run("), 1)

    def test_a_refusal_is_not_repeated_and_a_hiccup_is(self):
        for error, calls in (("gh: Not Found (HTTP 404)", 1), ("gh: Bad Gateway (HTTP 502)", 3),
                             ("gh: slow down (HTTP 429)", 3)):
            done = subprocess.CompletedProcess([], 1, "", error)
            with self.subTest(error), mock.patch.object(mm.time, "sleep"), \
                    mock.patch.object(mm.subprocess, "run", return_value=done) as call:
                self.assertRaises(mm.ApiError, mm.gh_api, "x")
                self.assertEqual(call.call_count, calls)

    def test_wrong_arguments(self):
        for args in (["--repo", "no-slash"], ["--rate", "linux"], ["--days", "0"]):
            with self.subTest(args):
                done = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
                self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
