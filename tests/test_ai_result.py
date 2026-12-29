"""Checks that the helper of action-to-script never reports success without proof. Standard library only."""
import json
import os
import subprocess
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "fullstack-skills" / "skills" / "action-to-script" / "scripts"
HEAD = "import sys\nfrom ai_result import Run\nPY = sys.executable\n"


class AiResult(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_code(self, body, *args):
        """Runs a script that uses the helper and returns (exit code, result)."""
        script = self.dir / "script.py"
        script.write_text(HEAD + body, encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": str(SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run([sys.executable, str(script), *args], cwd=self.dir, env=env,
                              capture_output=True, text=True, timeout=60)
        lines = done.stdout.splitlines()
        self.assertEqual(len(lines), 1, done.stdout + done.stderr)
        return done.returncode, json.loads(lines[0])

    def test_ok_needs_a_check_after_the_last_change(self):
        change = "    run.cmd('a', [PY, '-c', 'print(1)'], changes='x')\n"
        check = "    run.check('c', True)\n"
        nothing = "    run.cmd('a', [PY, '-c', 'print(1)'])\n"
        for body, expected in ((nothing, (3, "unverified")), (change, (3, "unverified")), (check + change, (3, "unverified")),
                               (change + check, (0, "ok"))):
            with self.subTest(body):
                code, result = self.run_code("with Run('t') as run:\n" + body)
                self.assertEqual((code, result["status"]), expected)

    def test_failure_names_the_step_and_what_was_changed(self):
        code, result = self.run_code(
            "with Run('t', plan=['a', 'b', 'c']) as run:\n"
            "    run.cmd('a', [PY, '-c', 'pass'], changes='made x')\n"
            "    run.cmd('b', [PY, '-c', 'import sys; print(\"noise\"); print(\"error: no\"); sys.exit(4)'], hint='h')\n")
        self.assertEqual((code, result["status"]), (1, "failed"))
        self.assertEqual(result["failed"], {"step": "b", "exit": 4, "error": "error: no", "hint": "h"})
        self.assertEqual((result["done"], result["not_run"], result["changed"]), (["a"], ["c"], ["made x"]))

    def test_a_step_that_fails_halfway_may_have_changed_something(self):
        half = "open('half.txt', 'w').close(); "
        for body in (f"run.cmd('b', [PY, '-c', \"{half}raise SystemExit(1)\"], changes='made half')",
                     f"run.cmd('b', [PY, '-c', \"{half}import time; time.sleep(30)\"], changes='made half', timeout=1)",
                     "run.do('b', lambda: (open('half.txt', 'w').close(), 1 / 0), changes='made half')"):
            with self.subTest(body):
                code, result = self.run_code(
                    f"with Run('t') as run:\n    run.cmd('a', [PY, '-c', 'pass'], changes='made a')\n    {body}\n")
                self.assertTrue((self.dir / "half.txt").exists())
                self.assertEqual((code, result["changed"], result["maybe_changed"]), (1, ["made a"], ["made half"]))

    def test_no_maybe_when_the_step_did_not_start_or_did_finish(self):
        for body in ("run.cmd('b', ['no-such-command-xyz'], changes='x')",
                     "run.do('b', lambda: 1, changes='x'); run.check('c', False)"):
            with self.subTest(body):
                self.assertNotIn("maybe_changed", self.run_code(f"with Run('t') as run:\n    {body}\n")[1])

    def start_and_wait_for_step(self, step):
        """Starts a script that makes a change, prints a secret and then hangs. Returns the process and its state."""
        script = self.dir / "slow.py"
        script.write_text(HEAD + "with Run('slow', secrets=['s3cr3t-value']) as run:\n"
                          "    print('from the script s3cr3t-value')\n"
                          "    run.cmd('change', [PY, '-c', 'print(\"token s3cr3t-value\")'], changes='made a ticket')\n"
                          "    run.cmd('wait', [PY, '-c', 'import time; print(\"s3cr3t-value\", flush=True); time.sleep(20)'],"
                          " changes='sent a message')\n", encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": str(SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.Popen([sys.executable, str(script)], cwd=self.dir, env=env, stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.stdout.close)
        for _ in range(200):
            for path in (self.dir / ".ai-runs").glob("*.state.json"):
                try:
                    state = json.loads(path.read_text(encoding="utf-8"))
                except ValueError:  # caught while it was being written
                    continue
                if state["step"] == step:
                    return proc, state
            time.sleep(0.05)
        proc.kill()
        self.fail("the script never reached the step")

    def everything_in_the_logs(self):
        return "".join(p.read_text(encoding="utf-8") for p in (self.dir / ".ai-runs").glob("*.*"))

    def test_a_killed_script_leaves_its_state_and_no_secret(self):
        proc, _ = self.start_and_wait_for_step("wait")
        if os.name == "nt":     # the child too, or it keeps the folder in use
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            proc.kill()
        self.assertEqual(proc.communicate()[0], "")
        state = json.loads(next((self.dir / ".ai-runs").glob("*.state.json")).read_text(encoding="utf-8"))
        self.assertEqual((state["changed"], state["maybe_changed"]), (["made a ticket"], ["sent a message"]))
        self.assertIn("token ***", self.everything_in_the_logs())
        self.assertNotIn("s3cr3t", self.everything_in_the_logs())

    @unittest.skipIf(os.name == "nt", "Windows has no SIGTERM to catch")
    def test_a_request_to_stop_still_gives_a_result(self):
        proc, _ = self.start_and_wait_for_step("wait")
        proc.send_signal(signal.SIGTERM)
        result = json.loads(proc.communicate(timeout=10)[0])
        self.assertEqual((proc.returncode, result["status"], result["maybe_changed"]),
                         (1, "failed", ["sent a message"]))

    def test_a_finished_script_leaves_no_state(self):
        for body in ("run.check('c', True)", "run.check('c', False)"):
            self.run_code(f"with Run('t') as run:\n    {body}\n")
        self.assertEqual(list((self.dir / ".ai-runs").glob("*.state.json")), [])

    def test_the_error_is_shown_and_not_the_noise(self):
        code, result = self.run_code(
            "with Run('t') as run:\n"
            "    run.cmd('a', [PY, '-c', '[print(\"suite\", i, \"passed, 0 failed, errors: 0\") for i in range(40)];"
            " print(\"AssertionError: expected 3 got 4\"); raise SystemExit(1)'])\n")
        self.assertEqual(result["failed"]["error"], "AssertionError: expected 3 got 4")
        code, result = self.run_code(
            "with Run('t') as run:\n"
            "    run.cmd('a', [PY, '-c', '[print(\"error number\", i, \"x\" * 200) for i in range(50)]; raise SystemExit(1)'])\n")
        error = result["failed"]["error"]
        self.assertIn("error number 0 ", error)
        self.assertIn("error number 49 ", error)
        self.assertLessEqual(len(error), 1200)

    def test_every_way_to_stop_is_a_failure(self):
        for body in ("1/0", "sys.exit(0)", "run.cmd('a', ['no-such-command-xyz'])", "run.check('c', False)",
                     "run.do('a', lambda: open('missing/file'))",
                     "run.cmd('a', [PY, '-c', 'import time; time.sleep(30)'], timeout=1)"):
            with self.subTest(body):
                code, result = self.run_code(f"with Run('t') as run:\n    run.check('before', True)\n    {body}\n")
                self.assertEqual((code, result["status"]), (1, "failed"))

    def test_dry_run_changes_nothing(self):
        code, result = self.run_code(
            "with Run('t', dry_run=True) as run:\n"
            "    run.do('a', lambda: open('made.txt', 'w').close(), changes='made.txt')\n")
        self.assertEqual((code, result["status"], result["would_change"]), (0, "dry_run", ["made.txt"]))
        self.assertFalse((self.dir / "made.txt").exists())

    def test_secrets_are_masked_in_result_and_log(self):
        code, result = self.run_code(
            "with Run('t', secrets=['s3cr3t']) as run:\n"
            "    run.cmd('a', [PY, '-c', 'print(\"error \" + \"x\" * 290 + \"s3cr3t\"); raise SystemExit(1)'])\n")
        everything = json.dumps(result) + "".join(p.read_text(encoding="utf-8")
                                                  for p in (self.dir / ".ai-runs").glob("*.log"))
        self.assertEqual(code, 1)
        self.assertNotIn("s3c", everything)

    def test_a_script_with_secrets_still_gets_the_real_output(self):
        key = "-----BEGIN KEY-----\\nabcdefghijkl\\nmnopqrstuvwx\\n-----END KEY-----"
        code, result = self.run_code(
            f"key = '{key}'\n"
            "with Run('t', secrets=['abc123', 'abc123-longer', key]) as run:\n"
            "    out = run.cmd('a', [PY, '-c', 'import sys; print(sys.argv[1]); print(\"abc123-longer\")', key])\n"
            "    run.check('real value', out == key + chr(10) + 'abc123-longer' + chr(10), repr(len(out)))\n")
        self.assertEqual((code, result["status"]), (0, "ok"), result)
        for part in ("abcdefghijkl", "mnopqrstuvwx", "longer", "abc123"):
            self.assertNotIn(part, self.everything_in_the_logs())

    def test_long_output_stays_out_of_the_result(self):
        code, result = self.run_code(
            "with Run('t') as run:\n"
            "    out = run.cmd('a', [PY, '-c', 'for i in range(3000): print(\"passed\", i)'])\n"
            "    print('noise')\n"
            "    run.data['tests'] = out.count('passed')\n"
            "    run.data['rows'] = list(range(5000))\n"
            "    run.check('3000 tests', run.data['tests'] == 3000)\n")
        self.assertEqual((code, result["data"]["counts"]), (0, {"tests": 3000, "rows": 5000}))
        self.assertLess(len(json.dumps(result)), 500)

    def test_logs_stay_out_of_git(self):
        self.run_code("with Run('t') as run:\n    run.check('c', True)\n")
        self.assertEqual((self.dir / ".ai-runs" / ".gitignore").read_text(encoding="utf-8").strip(), "*")


if __name__ == "__main__":
    unittest.main()
