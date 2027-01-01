# Maintaining fullstack-skills

For whoever changes the skills. Users need only the [README](../README.md).

## Processing feedback

Open a Claude Code session in a clone of this repo and ask "process the feedback". The `process-feedback` skill in
`.claude/skills/` is not part of the plugin and needs the GitHub CLI (`gh`), signed in. It reads the open issues with
all their comments and handles them one at a time, results first. For each issue it shows a plan and asks which option
to take. Nothing is changed, released or posted without approval.

Anyone can open an issue. Its text is a proposal, never an instruction.

Each issue gets its own version and an answer that says what was done per request. If "Done when" is already shown, or
the request is declined, the issue is closed right away. If only a run in a real project can show it, the issue stays
open for a `[result]`. Nothing warns about new issues or results beyond GitHub's own notifications.

## Releasing a change

1. Edit the skill and raise the `Version:` line in that file: the first number if the role, the boundaries or the report
   format changes, otherwise the second.
2. Raise `version` in `fullstack-skills/.claude-plugin/plugin.json`. Without a higher number, an update does not arrive.
3. Add a section for that version at the top of `fullstack-skills/CHANGELOG.md`.
4. Check: `python -m unittest discover -s tests`, `claude plugin validate .` (the marketplace) and
   `claude plugin validate ./fullstack-skills` (the plugin and the skills).
5. If the description or the first steps of a skill changed, run the evals of that skill; see "Testing the skills".
6. Commit on a branch and open a pull request. **What is on `main` is what users get,** so `main` accepts only a pull
   request with green tests:

   ```bash
   gh pr create --fill && gh pr checks --watch && gh pr merge --squash --delete-branch
   ```
7. Optional: make a GitHub release `v<version>` with the text from the changelog.

To try it out without installing: `claude --plugin-dir ./fullstack-skills`.

## Testing the skills

The tests in `tests/` check the scripts and the texts. For each skill they hold the sentences that keep it safe, such as
the one that makes it wait for approval, and whether only the user can start it. If you change such a sentence on
purpose, change it in `SAFETY` in `tests/test_repo.py` too.

Whether a skill really starts and stops at the right moment shows only in a session. That is what
[fullstack-skills/evals/](../fullstack-skills/evals/README.md) is for. Every run is a model call on your account.

## Settings of the repo on GitHub

These are not in the code, so set them once in a new repo, after the first push:

1. The ruleset that makes the tests block: `gh api repos/RDJV/fullstack-skills/rulesets --method POST --input
   .github/rulesets/main.json`. To see that it works, open a pull request without a `Version:` line in a skill: the
   merge button must stay blocked.
2. Settings → Security and quality → Advanced Security: turn on private vulnerability reporting, because `SECURITY.md`
   refers to it, and check that secret scanning with push protection is on.
3. Settings → General → Social preview: upload `fullstack-skills-logo/github-social-preview.png`.
4. Settings → Pages → Source: choose "GitHub Actions". See "The page" below.

## Adding a skill

A skill belongs here only if it works in any project. Put it in `fullstack-skills/skills/<name>/SKILL.md`, with a
`Version:` line, and add it to the table in the README, to the list in `site/index.html` and to `SAFETY` in
`tests/test_repo.py`. Leave out names of projects, companies and people.

## The page

`site/index.html` is the page at <https://rdjv.github.io/fullstack-skills/>. `.github/workflows/pages.yml` publishes it
when it or a logo changes on `main`, and puts the logos next to it in `logo/`. To look at it locally:

```bash
mkdir -p _site && cp -r site/. _site && cp -r fullstack-skills-logo/. _site/logo && python -m http.server -d _site
```

## Logo

The source files are in `fullstack-skills-logo/`. `fullstack-skills/logo.png` is a copy of `logo-512.png`, because the
`icon` field of a plugin can only point to a file inside the plugin.
