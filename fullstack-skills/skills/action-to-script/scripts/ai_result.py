# SPDX-License-Identifier: MIT-0
"""ai_result: run steps quietly and print ONE compact JSON line for an AI agent.

Copy this file next to the scripts that use it. Python 3.9+, standard library only.

stdout    : exactly one JSON line, the result
log file  : everything else (command output, print(), tracebacks)
state file: <log>.state.json, only while the script runs. If it is still there and there was no JSON line,
            the script was killed: the file says how far it got
exit      : 0 ok or dry_run | 1 failed | 2 wrong arguments (argparse) | 3 unverified
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

VERSION = "1.1"
MAX_ERROR_LINES = 12
MAX_ERROR_CHARS = 1200
MAX_DATA_CHARS = 2000
ERROR_RE = re.compile(r"\b(\w*errors?|\w*exception|failed|failures?|fatal|denied|not found)\b", re.I)
NO_ERROR_RE = re.compile(r"\b(0|no) (errors?|failed|failures?)\b|\b(errors?|failed|failures?) ?[:=] ?0\b", re.I)


class StepFailed(Exception):
    def __init__(self, message, exit_code=None, hint=None):
        super().__init__(message)
        self.exit_code, self.hint = exit_code, hint


class _MaskedLog:
    """The log file. Masks secrets before they reach the disk, because a killed script can't clean up."""

    def __init__(self, path, mask):
        self._file, self._mask = open(path, "w+", encoding="utf-8", errors="replace"), mask

    def write(self, text):
        self._file.write(self._mask(text))
        return len(text)

    def __getattr__(self, name):
        return getattr(self._file, name)


class Run:
    """with Run("name", plan=["build", "deploy"]) as run: ..."""

    def __init__(self, name, plan=(), dry_run=False, secrets=(), log_dir=".ai-runs"):
        self.name, self.plan, self.dry_run = name, list(plan), dry_run
        self.secrets = sorted((s for s in secrets if s), key=len, reverse=True)  # longest first: one can hold another
        self.data, self.warnings = {}, []
        self.done, self.checks, self.changed, self.would_change = [], [], [], []
        self.maybe_changed = []  # started, but not known to have finished
        self.current = None
        self.proved = False  # a check passed after the last change
        folder = Path(log_dir)
        folder.mkdir(parents=True, exist_ok=True)
        ignore = folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")  # keeps the logs out of git
        stamp = time.strftime("%Y%m%d-%H%M%S")
        self.log_path = folder / f"{name}-{stamp}-{os.getpid()}.log"
        self.state_path = self.log_path.with_suffix(".state.json")

    def __enter__(self):
        self._stdout = sys.stdout
        self._log = _MaskedLog(self.log_path, self._mask)
        sys.stdout = self._log  # a stray print() must not break the JSON line
        self._old_term = None
        if os.name != "nt" and threading.current_thread() is threading.main_thread():
            self._old_term = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # still gives a result
        self._save_state()
        return self

    # --- building blocks -------------------------------------------------
    def cmd(self, step, args, changes=None, timeout=600, cwd=None, env=None, hint=None):
        """Run a command, given as a list. Returns its output; stops the run on a non-zero exit.

        changes: what this alters outside the script. Recorded on success, skipped in a dry run.
        """
        self.current = step
        if changes and self.dry_run:
            self.would_change.append(changes)
            return ""
        exe = self._find(str(args[0]), cwd)
        if not exe:
            raise StepFailed(f"command not found: {args[0]}", hint=hint)
        print(f"\n=== {step}: {' '.join(map(str, args))}", flush=True)
        self._start(changes)
        start = self._log.seek(0, 2)
        # With secrets the output passes through this script, so that it is masked before it is stored.
        proc = subprocess.Popen(
            [exe, *map(str, args[1:])], stdout=subprocess.PIPE if self.secrets else self._log.fileno(),
            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=cwd, env={**os.environ, **(env or {})},
            start_new_session=os.name != "nt")
        lines, reader = [], None
        if self.secrets:
            reader = threading.Thread(target=self._copy, args=(proc.stdout, lines), daemon=True)
            reader.start()
        try:
            code = proc.wait(timeout=timeout)
        except BaseException as exc:
            self._kill(proc)
            if not isinstance(exc, subprocess.TimeoutExpired):
                raise
            output = self._output(start, lines, reader)
            raise StepFailed(f"timeout after {timeout}s\n{self._excerpt(output)}", hint=hint) from None
        output = self._output(start, lines, reader)
        if code != 0:
            raise StepFailed(self._excerpt(output) or "no output", code, hint)
        self._finish(step, changes)
        return output

    def do(self, step, func, changes=None, hint=None):
        """Run a Python function as a step. Same rules as cmd()."""
        self.current = step
        if changes and self.dry_run:
            self.would_change.append(changes)
            return None
        print(f"\n=== {step}", flush=True)
        self._start(changes)
        try:
            value = func()
        except StepFailed:
            raise
        except Exception as exc:
            traceback.print_exc(file=self._log)
            raise StepFailed(f"{type(exc).__name__}: {exc}", hint=hint) from exc
        self._finish(step, changes)
        return value

    def check(self, what, passed, detail="", hint=None):
        """Prove the outcome. Without a check after the last change the status is 'unverified'."""
        self.current = f"check: {what}"
        if not passed:
            raise StepFailed(str(detail) or "check did not pass", hint=hint)
        self.checks.append(what)
        self.proved = True

    # --- result ----------------------------------------------------------
    def __exit__(self, kind, exc, tb):
        if kind is SystemExit or kind is KeyboardInterrupt:
            exc = StepFailed("script was stopped before it finished")
        elif exc and not isinstance(exc, StepFailed):
            traceback.print_exception(kind, exc, tb, file=self._log)
            exc = StepFailed(f"{kind.__name__}: {exc}")
        status = ("failed" if exc else "dry_run" if self.dry_run
                  else "ok" if self.proved else "unverified")
        result = {"status": status, "script": self.name}
        if exc:
            result["failed"] = {k: v for k, v in {
                "step": self.current or "start", "exit": exc.exit_code,
                "error": self._mask(str(exc)).strip()[:MAX_ERROR_CHARS], "hint": exc.hint}.items() if v is not None}
            result["done"] = self.done
            result["not_run"] = [s for s in self.plan if s not in self.done and s != self.current]
        result["checked"] = self.checks
        result["changed"] = self.changed
        result["maybe_changed"] = self.maybe_changed
        result["would_change"] = self.would_change
        result["data"] = self._fit(self.data)
        result["warnings"] = self.warnings
        result = {k: v for k, v in result.items() if v not in ([], {}, None)}
        if status != "ok":
            result["log"] = self.log_path.as_posix()
        self._log.close()
        sys.stdout = self._stdout
        if self._old_term is not None:
            signal.signal(signal.SIGTERM, self._old_term)
        line = self._mask(json.dumps(result, ensure_ascii=True, separators=(",", ":"), default=str))
        print(line, flush=True)
        self.state_path.unlink(missing_ok=True)
        sys.exit({"failed": 1, "unverified": 3}.get(status, 0))

    # --- internals -------------------------------------------------------
    def _start(self, changes):
        if changes:
            self.maybe_changed.append(changes)
        self._save_state()

    def _finish(self, step, changes):
        self.done.append(step)
        if changes:
            self.maybe_changed.remove(changes)
            self.changed.append(changes)
            self.proved = False
        self._save_state()

    def _save_state(self):
        state = {"status": "running", "script": self.name, "step": self.current, "done": self.done,
                 "changed": self.changed, "maybe_changed": self.maybe_changed, "log": self.log_path.as_posix()}
        self.state_path.write_text(self._mask(json.dumps(state, default=str)), encoding="utf-8")

    @staticmethod
    def _find(name, cwd):
        """Full path of a command. Also finds mvn.cmd on Windows, and ./gradlew relative to cwd."""
        if cwd and os.path.dirname(name) and not os.path.isabs(name):
            name = os.path.join(cwd, name)
        found = shutil.which(name)
        return os.path.abspath(found) if found else None

    def _copy(self, pipe, lines):
        for raw in pipe:
            line = raw.decode("utf-8", "replace")
            lines.append(line)
            try:
                self._log.write(line)
            except ValueError:  # the run is over; a background process is still printing
                return

    def _output(self, start, lines, reader):
        """What the command printed, unmasked, because the script may need the real value."""
        if reader:
            reader.join(timeout=5)  # a process left in the background can hold the pipe open
            return "".join(lines).replace("\r\n", "\n")
        self._log.flush()
        with open(self.log_path, "rb") as f:
            f.seek(start)
            text = f.read().decode("utf-8", "replace")
        self._log.seek(0, 2)
        return text.replace("\r\n", "\n")

    def _excerpt(self, text):
        """The first and last lines that name an error, else the tail. Masked first, so no secret is cut in half."""
        lines = [ln.rstrip() for ln in self._mask(text).splitlines() if ln.strip()]
        hits = list(dict.fromkeys(ln for ln in lines if ERROR_RE.search(NO_ERROR_RE.sub("", ln))))
        if len(hits) > MAX_ERROR_LINES:
            hits = hits[:4] + hits[4 - MAX_ERROR_LINES:]
        picked = hits or lines[-MAX_ERROR_LINES:]
        width = 300 if sum(len(ln[:300]) + 1 for ln in picked) <= MAX_ERROR_CHARS else MAX_ERROR_CHARS // len(picked) - 1
        return "\n".join(ln[:width] for ln in picked)

    def _fit(self, data):
        text = json.dumps(data, ensure_ascii=False, default=str)
        if len(text) <= MAX_DATA_CHARS:
            return data
        path = self.log_path.with_suffix(".data.json")
        path.write_text(self._mask(json.dumps(data, ensure_ascii=False, indent=1, default=str)),
                        encoding="utf-8")
        return {"too_large": len(text), "file": path.as_posix(),
                "counts": {k: len(v) if isinstance(v, (list, dict, str)) else v
                           for k, v in data.items()}}

    def _mask(self, text):
        for secret in self.secrets:
            # The lines of a secret such as a private key, too: command output is masked line by line.
            for part in (secret, *(ln.strip() for ln in secret.splitlines() if len(ln.strip()) >= 8)):
                for form in (part, json.dumps(part)[1:-1], json.dumps(part, ensure_ascii=False)[1:-1]):
                    text = text.replace(form, "***")
        return text

    @staticmethod
    def _kill(proc):
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
