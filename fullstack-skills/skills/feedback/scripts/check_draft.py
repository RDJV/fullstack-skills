#!/usr/bin/env python3
"""Look for text that would identify a project or a person, before a draft becomes a public issue.

Usage: python check_draft.py DRAFT [--title TITLE] [--root PROJECT] [--name NAME ...]

DRAFT     the file with the text of the issue or comment
--root    the project the feedback comes from: its folder, package, git remote and git user may not be in the text
--name    another name that may not be in it: a company, client, product or colleague. Can be repeated

Prints "must fix" and "look at" lines. Exit code 0: nothing to fix, 1: something to fix, 2: wrong arguments.
Sends nothing. A safety net, not the judge: it can't recognize a name nobody told it about.
Adapted from feedback.py in project-agents. Python 3.9 or newer, standard library only.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = "RDJV/fullstack-skills"
# Words that identify nobody, and the names of the two public plugins themselves.
GENERIC = {"app", "apps", "api", "web", "src", "main", "master", "test", "tests", "docs", "core", "server", "client",
           "frontend", "backend", "project", "workspace", "repo", "code", "user", "admin", "root", "home", "skills",
           "fullstack-skills", "project-agents"}
MAIL_HOSTS = {"gmail", "outlook", "hotmail", "users", "icloud", "proton", "protonmail", "yahoo", "live"}
KNOWN_KEYS = re.compile(r"(?:UTF|ISO|SHA|RFC|CVE|CWE|PROJ|ABC|SOC|GPT)-\d+")
SECRET = re.compile(r"gh[pousr]_\w{20,}|github_pat_\w{20,}|\bsk-[\w-]{20,}|\bAKIA[0-9A-Z]{16}\b|xox[abp]-[\w-]{10,}"
                    r"|-----BEGIN |(?i:\b(?:password|passwd|secret|token|api[_-]?key)\b\s*[:=]\s*['\"]?[\w/+.-]{8,})")
PATH = re.compile(r"(?<![\w/])(?:[A-Za-z]:[\\/][\w.-]|~/[\w.-]|/(?:Users|home)/[\w.-])")
MANIFESTS = (("package.json", r'"name"\s*:\s*"([^"]+)"'), ("pyproject.toml", r"^name\s*=\s*[\"']([^\"']+)"),
             ("composer.json", r'"name"\s*:\s*"([^"]+)"'), ("pom.xml", r"<artifactId>\s*([^<\s]+)"),
             ("go.mod", r"^module\s+(\S+)"), ("Cargo.toml", r'^name\s*=\s*"([^"]+)"'))


def git(root, *args):
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def project_names(root):
    """Names that would identify the project or its people."""
    root = Path(root).resolve()
    names = {root.name}
    for file, pattern in MANIFESTS:
        try:
            found = re.search(pattern, (root / file).read_text(encoding="utf-8", errors="replace"), flags=re.M)
        except OSError:
            continue
        if found:
            names.update(re.split(r"[/@]", found.group(1)))
    remote = re.search(r"[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", git(root, "remote", "get-url", "origin"))
    if remote:
        names.update(remote.groups())
    user, mail = git(root, "config", "user.name"), git(root, "config", "user.email")
    names.update({user, *user.split()})
    if "@" in mail:
        domain = mail.split("@", 1)[1].split(".")[0]
        names.update({domain} - MAIL_HOSTS)
    return {n for n in names if len(n) >= 3 and n.lower() not in GENERIC}


def check(text, names=()):
    """Returns (must fix, look at)."""
    must, look = [], []
    code_start = None
    for no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            if code_start and no - code_start > 6:
                look.append(f"line {code_start}: a code block of {no - code_start - 1} lines; describe it instead")
            code_start = None if code_start else no
        rest = re.sub(re.escape(REPO), "", line, flags=re.I)      # the public repo itself may be named
        for name in sorted(set(names), key=len, reverse=True):
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", rest, flags=re.I):
                must.append(f"line {no}: '{name}' identifies the project or a person")
        if re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", rest):
            must.append(f"line {no}: an e-mail address")
        if PATH.search(rest):
            must.append(f"line {no}: a path that shows a user name or the layout of a machine")
        if SECRET.search(rest):
            must.append(f"line {no}: looks like a password, token or key")
        for link in re.findall(r"https?://[^\s)>\]]+", line):
            if not re.match(rf"https://github\.com/{REPO}(?![\w-])", link, flags=re.I):
                look.append(f"line {no}: a link; does it point at the project or its organization?")
        for key in re.findall(r"(?<![\w-])[A-Z][A-Z0-9]{1,9}-\d+(?![\w])", rest):
            if not KNOWN_KEYS.fullmatch(key):
                look.append(f"line {no}: {key} looks like a ticket key")
        if re.search(r"<[a-z][^<>`]* [^<>`]*>|^(?:Skill|Project): .*<", re.sub(r"`[^`]*`", "", rest)):
            must.append(f"line {no}: template text that was not filled in")
    return must, look


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Look for text that identifies a project or person.")
    parser.add_argument("draft")
    parser.add_argument("--title", default="")
    parser.add_argument("--root")
    parser.add_argument("--name", action="append", default=[])
    args = parser.parse_args()
    try:
        body = Path(args.draft).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        parser.error(f"can't read the draft: {error}")
    if args.root and not Path(args.root).is_dir():
        parser.error("--root is not a folder")
    names = {n for n in args.name if n} | (project_names(args.root) if args.root else set())
    must, look = check(body, names)
    if args.title:
        title_must, title_look = check(args.title, names)
        must = [m.replace("line 1:", "title:") for m in title_must] + must
        look = [m.replace("line 1:", "title:") for m in title_look] + look
    for kind, lines in (("must fix", must), ("look at", look)):
        for line in lines:
            print(f"{kind}: {line}")
    print(f"{len(must)} to fix, {len(look)} to look at; checked against {len(names)} names")
    return 1 if must else 0


if __name__ == "__main__":
    sys.exit(main())
