# Changelog

## 1.7.2 (2027-01-01)

- `reduce-ci-minutes` 1.2, for a runner of your own: looks at the type of disk before it proposes a place and a number of jobs at once, and advises one job at a time on a hard disk. Every job sees its work directory at the same path. A new proof measures whether the clock steps back, with `systemd-timesyncd` as the first cause to look for; the user decides what to do with the outcome. More than one job at once is advised only after three green runs in a row of the project's own workflow. (#3)

## 1.7.1 (2026-12-31)

- `reduce-ci-minutes` 1.1: warns that an update of WSL can restart Windows without asking. If cgroup v2 is missing, it looks at the WSL version and tries a setting first. An update is prepared by Claude and run by the user, with `/norestart`, a checked download and a way back looked up in advance. The exit codes 3010 and 1641 count as "restart", not as "failed". Afterwards every distribution and Docker Desktop has to start before the work on the runner goes on. (#2)

## 1.7.0 (2026-12-29)

- `reduce-ci-minutes` 1.0: new. Measures the GitHub Actions minutes of a project per job, event and operating system, proposes measures with their saving and what they give up, and carries out the chosen ones in one pull request that shows the checks before and after. Can move Linux jobs to a separate WSL environment and Windows jobs to Windows Sandbox on the user's own computer, for private repositories only. Only starts when you type it.
- Its script `measure_minutes.py` (Python 3.9 or newer, needs `gh`) only reads. It counts older attempts, leaves out the copies GitHub lists after a re-run, and says `INCOMPLETE` when something is missing. `tests/test_measure_minutes.py` guards that.
- The part about a runner of your own holds requirements and proofs, not a finished installation: it hasn't been tried on a real computer yet.

## 1.6.0 (2026-12-28)

First version meant for a public repo, with the outcome of an assessment by `devsecops-lead`.

Skills:

- `action-to-script` 1.1: a result after a failure also says what *may* have changed (`maybe_changed`), because the step stopped halfway. A script that is killed from outside leaves a state file. Secrets are masked before they reach the log instead of afterwards. The error in the result is the real one, not a line such as `0 failed`. The skill says how much time to give the call, and offers to replace an older copy of the helper; that has a `VERSION` now. The copied files are free to use without conditions (MIT-0).
- `feedback` 3.0: issues are public now. The text is in English and leaves out everything traceable: names, links, ticket keys, paths and open weaknesses of a project. A script (`check_draft.py`, Python 3.9 or newer) checks that before you see the text. The route for project-specific skills is gone.
- `devsecops-lead` 2.2: looks who can read the repo before it writes a report with open weaknesses; for a public repo the report goes outside it. Can no longer edit files. Has an approach for projects that consist of instructions, such as skills and prompts.
- `devsecops-lead` 2.2, `ea-stakeholder-brief` 3.1 and `retro` 3.2: no longer write in Dutch when the language is unclear, but in the user's language. The first two have a shorter description.
- `devsecops-lead`, `ea-stakeholder-brief`, `retro`, `implement-plan` 2.2, `improve-handoff` 1.3, `procedures-to-skills` 2.1 and `trim-context` 2.2: treat the text they read as input, never as an order.

Repo:

- License: Apache 2.0, with a NOTICE file. A security policy.
- The README is written for users; processing feedback and releasing moved to `docs/MAINTAINING.md`.
- The tests guard the sentences that keep each skill safe, such as the one that makes it wait for approval, and the files a skill refers to. `evals/` shows in real sessions whether the skills start and stop at the right moment.
- The tests run on GitHub on Windows, macOS and Linux. A ruleset lets only a tested pull request into `main`.
- New: issue templates.

## 1.5.0 (2026-12-28)

- `action-to-script` 1.0: new. Turns repeated actions into one script that returns a single JSON line: what succeeded, what was verified, what changed and the data needed next. The script says `ok` only if a check passed after the last change. Comes with a helper (`scripts/ai_result.py`, Python 3.9 or newer) and an example; `tests/test_ai_result.py` guards the result format.
- The plugin has a logo (`logo.png`), set as `icon` in `plugin.json`. The README shows it too.

## 1.4.0 (2026-12-24)

All skills are now in English. Apart from `feedback`, how they work has not changed. Reports still follow the language of the project, and answers that of the user.

- `ea-stakeholder-brief` 3.0: new name of `ea-verantwoording`, translated.
- `procedures-to-skills` 2.0: new name of `procedures-naar-skills`, translated.
- `devsecops-lead` 2.1, `improve-handoff` 1.2 and `retro` 3.1: translated.
- `feedback` 2.0: translated. An idea now gets `[idea]` in the title instead of `[idee]`. If an open issue already covers the subject, the skill proposes a comment there with only what is new; for a closed one it makes a new issue that names it. New is the `[result]`: a comment that says whether a released change works in a real project, so the issue can be closed.
- `automate-cve-response` 1.1, `context-rot-audit` 1.2, `implement-plan` 2.1, `trim-context` 2.1 and `tune-agent-models` 1.2: were already in English; the version line is now `Version:` everywhere instead of `Versie:`.
- The README, this changelog and the descriptions of the plugin and the marketplace are in English too.

## 1.3.0 (2026-12-24)

- `automate-cve-response` 1.0: new. Looks at a project's stack and builds, one part at a time after approval, a system that finds CVEs in CI and in production, assesses and reports them, fixes them where possible and closes them again. The parts and pitfalls are in `blueprint.md`.
- `implement-plan` 2.0: new name of `plan-uitvoeren`, now in English. Progress is now kept in `~/plan-progress/` instead of `~/plan-voortgang/`.
- `retro` 3.0: every claim must be checked against the source, and the report has a fixed section on the effect of earlier proposals. Reason: a review found two incorrect claims in a retro.
- `trim-context` 2.0: counts rules without `paths` in what subagents load, also reports auto memory and MCP servers, and repairs the loss check (`TMP_DIR` was never set). It leaves procedures to `procedures-naar-skills`, and making agents lighter to `project-agents:streamline-agents` if that is available.
- `devsecops-lead` 2.0: the report has a fixed section on the follow-up of earlier recommendations, and the D-numbers continue across reports.
- `ea-verantwoording` 2.0: supports a follow-up version, with what changed and what happened to the requested decisions. At most 2,000 words, not counting the appendix.
- `context-rot-audit` 1.1 and `procedures-naar-skills` 1.1: include `AGENTS.md`. The audit follows the project's report folder and answers in the user's language.
- `tune-agent-models` 1.1: explains that a skill's `model` and `effort` apply for one turn only, and `model` only when the user types the skill.
- `context-rot-audit`, `procedures-naar-skills`, `trim-context` and `tune-agent-models` no longer set a `model` themselves; they run on the session's model.
- `implement-plan` builds through a repo's own workflow, if it has one.
- `feedback` 1.4: covers every skill in the plugin, without a list of names.

## 1.2.0 (2026-12-22)

- `plan-uitvoeren` 1.0: new. Carries out an implementation plan (link or file) step by step: finds out what already exists, builds each step on a branch after approval and keeps the progress in `~/plan-voortgang/`. Merging, deploying and secrets stay with the user. Only starts when you call it yourself.
- `feedback` 1.3: knows `plan-uitvoeren`.

## 1.1.2 (2026-12-22)

- `retro` 2.0: taken from one project and made independent of that project. The skill also works without agents, finds the project's report folder and versioning rules itself, backs up proposals with a count, records the decision in the report and does not change skills or agents from plugins.
- `feedback` 1.2: knows the general `retro`.

## 1.1.1 (2026-12-22)

- `improve-handoff` 1.1: adjusted after a trial on a real team. The skill now first checks whether a test forbids preloading and, if so, has agents read the agreement through its path. It also respects proposals that were rejected earlier, leaves good descriptions alone and gives findings their own field in the handback.

## 1.1.0 (2026-12-22)

- `improve-handoff` 1.0: new. Examines how a project's agents take on work and hand it back, proposes improvements and, after approval, records the handoff in a project skill `agent-handoff`.
- `context-rot-audit` 1.0: new. Checks `CLAUDE.md` files, `.claude/rules/`, agent prompts and skills for instructions that are stale, duplicate, conflicting or unnecessary, and only changes them after approval of the diffs. Only starts when you call it yourself.
- `procedures-naar-skills` 1.0: new. Moves procedures that apply to only one kind of task out of CLAUDE.md and agent prompts into their own skills, after approval per skill.
- `trim-context` 1.0: new. Measures the context that every session and every subagent loads at startup, proposes a leaner layout and only moves text after approval. Only starts when you call it yourself.
- `tune-agent-models` 1.0: new. Proposes a suitable model and effort for each agent and skill, with a trial for risky changes, and after approval edits only the frontmatter. Only starts when you call it yourself.
- `feedback` 1.1: knows `improve-handoff`, `context-rot-audit` and `procedures-naar-skills`; also accepts feedback on `trim-context` and `tune-agent-models`.

## 1.0.0 (2026-12-22)

- `devsecops-lead` 1.1: taken from one project and made independent of that project. The skill now works out the hard requirements itself from the project's documents, and also supports GitLab and package managers other than npm.
- `ea-verantwoording` 1.1: taken from one project and made independent of that project. The skill finds the plan itself if no path is given.
- `feedback` 1.0: new.
