# SPDX-License-Identifier: MIT-0
"""Create a git branch and commit all current changes.

Usage: python example_script.py --branch NAME --message TEXT [--dry-run]
Returns data: {branch, commit, files}
"""
import argparse

from ai_result import Run

p = argparse.ArgumentParser()
p.add_argument("--branch", required=True)
p.add_argument("--message", required=True)
p.add_argument("--dry-run", action="store_true")
a = p.parse_args()

with Run("commit-on-branch", plan=["status", "branch", "stage", "commit"], dry_run=a.dry_run) as run:
    files = run.cmd("status", ["git", "status", "--porcelain"]).splitlines()
    run.check("there are changes to commit", files, "working tree is clean")
    run.data["files"] = len(files)

    run.cmd("branch", ["git", "switch", "-c", a.branch], changes=f"created branch {a.branch}",
            hint="branch may already exist; choose another name")
    run.cmd("stage", ["git", "add", "-A"], changes="staged all changes")
    run.cmd("commit", ["git", "commit", "-m", a.message], changes="created 1 commit")

    if not a.dry_run:
        # Ask git again instead of trusting the exit codes above.
        branch = run.cmd("read branch", ["git", "branch", "--show-current"]).strip()
        run.check("on the new branch", branch == a.branch, f"on {branch}")
        left = run.cmd("read status", ["git", "status", "--porcelain"]).strip()
        run.check("working tree is clean", not left, left)
        run.data["branch"] = branch
        run.data["commit"] = run.cmd("read commit", ["git", "rev-parse", "--short", "HEAD"]).strip()
