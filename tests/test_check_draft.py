"""Checks that the anonymity check of the feedback skill finds what may not become public. Standard library only."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "fullstack-skills" / "skills" / "feedback" / "scripts" / "check_draft.py"
CLEAN = """Skill: retro 3.2
Project: a TypeScript app with six agents

## What happened
The skill read `<name>.md` and proposed two changes. CVE-2026-1234 and UTF-8 are no ticket keys.
See https://github.com/RDJV/fullstack-skills/issues/3.

## Done when
- The next run names the source.
"""


class CheckDraft(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "parcel-tracker"
        self.root.mkdir()
        (self.root / "package.json").write_text('{"name": "@acme-bv/tracker-web"}', encoding="utf-8")
        for args in (["init", "-q"], ["remote", "add", "origin", "git@github.com:acme-org/parcels.git"],
                     ["config", "user.name", "Jan Jansen"], ["config", "user.email", "jan@acmepost.example"]):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def check(self, text, *args):
        draft = self.root.parent / "draft.md"
        draft.write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPT), str(draft), "--root", str(self.root), *args],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def test_a_clean_draft_passes(self):
        code, out = self.check(CLEAN, "--title", "[feedback] retro: name the source")
        self.assertEqual(code, 0, out)
        self.assertIn("0 to fix, 0 to look at", out)

    def test_what_must_be_fixed(self):
        for text in ("In Parcel-Tracker it failed", "the tracker-web build", "the acme-bv scope", "acme-org has it",
                     "Jansen corrected it", "our acmepost server", "mail someone@else.example", "in C:/work/x",
                     "in /home/someone/x", "in ~/work/x", "token: abcdefgh1234", "ghp_" + "a" * 30,
                     "Project: <in general terms, no names>", "Skill: <name> <version>"):
            with self.subTest(text):
                code, out = self.check(CLEAN + text)
                self.assertEqual(code, 1, out)
                self.assertIn(f"must fix: line {len(CLEAN.splitlines()) + 1}: ", out)

    def test_what_a_person_has_to_judge(self):
        for text in ("see PAY-123", "see https://example.com/x", "```\n" + "x = 1\n" * 10 + "```"):
            with self.subTest(text):
                code, out = self.check(CLEAN + text)
                self.assertEqual((code, out.count("look at: ")), (0, 1), out)

    def test_title_and_extra_names(self):
        code, out = self.check(CLEAN, "--title", "[feedback] retro: fails for Globex", "--name", "globex")
        self.assertEqual(code, 1)
        self.assertIn("must fix: title: ", out)

    def test_a_secret_is_not_repeated(self):
        self.assertNotIn("abcdefgh1234", self.check("password = abcdefgh1234")[1])


if __name__ == "__main__":
    unittest.main()
