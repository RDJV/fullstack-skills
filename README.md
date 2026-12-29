<img src="fullstack-skills-logo/logo.svg" alt="fullstack-skills logo" width="128">

# fullstack-skills

Claude Code skills that work in any project: reviewing software and security, explaining and carrying out plans, handling
CVEs, lowering CI minutes, and keeping the instructions for Claude and its agents lean. Skills that change your code, instructions or agents
show a proposal first and wait for your approval. Two exceptions: a report or document is written right away, and so is
a script that you asked for.

## What's in it

| Where | Skill | What it does |
|---|---|---|
| plugin `fullstack-skills` | `devsecops-lead` | Reviews a project as a DevSecOps Lead: do the controls really work, and what evidence is there |
| | `ea-stakeholder-brief` | Turns a technical plan into a document that explains and justifies it to senior management |
| | `improve-handoff` | Examines how agents take on work and hand it back, and records the handoff in one place after approval |
| | `context-rot-audit` | Finds stale, duplicate, conflicting and unnecessary instructions for Claude, and proposes a diff for each finding; only starts when you type it |
| | `procedures-to-skills` | Moves procedures for one kind of task out of CLAUDE.md and agent prompts into skills, after approval; only starts when you type it |
| | `trim-context` | Measures what every session and every subagent loads at startup, and moves instructions after approval; only starts when you type it |
| | `tune-agent-models` | Matches the model and effort of agents and skills to their work; edits frontmatter only, after approval; only starts when you type it |
| | `retro` | Looks back on a session and proposes up to five improvements to CLAUDE.md, skills and agents; makes changes after approval |
| | `automate-cve-response` | Sets up a project's whole stack so that new CVEs are found, assessed, reported and, where possible, fixed automatically; builds one part at a time after approval |
| | `implement-plan` | Carries out an implementation plan step by step: finds out what already exists, builds each step after approval and remembers the progress; only starts when you type it |
| | `action-to-script` | Turns repeated actions into one script that returns a compact, verified result, so Claude needs fewer tool calls and tokens; needs Python 3.9 or newer |
| | `reduce-ci-minutes` | Measures what a project uses of GitHub Actions and lowers it without losing a check, after approval; can move Linux and Windows jobs to your own computer; needs `gh` and Python 3.9 or newer; only starts when you type it |
| | `feedback` | Records feedback or an idea as an issue in this repo; only starts when you type it |
| plugin `project-agents` | see [its own repo](https://github.com/RDJV/project-agents) | Optional second plugin, installed separately: a team of subagents for your project |
| `.claude/skills/` | `process-feedback` | For the maintainer: processes the issues; not part of the plugin |

## Installing

```bash
claude plugin marketplace add RDJV/fullstack-skills
claude plugin install fullstack-skills@fullstack-skills-marketplace
```

Start a new session. Type a command such as `/fullstack-skills:devsecops-lead`, or ask in plain words; skills marked "only
starts when you type it" need the command.

If `project-agents` is already installed from `project-agents-marketplace`, leave it that way: install it from
one of the two marketplaces, not from both.

To update, run this and then start a new session:

```bash
claude plugin marketplace update fullstack-skills-marketplace
claude plugin update fullstack-skills@fullstack-skills-marketplace
```

## Feedback

A run in a real project shows where a skill falls short. That becomes an issue in this repo, the issue becomes a change
to the skill, and the plugin update brings the change to every project.

```mermaid
flowchart TD
    run["Use a skill in a project"]
    issue["Open issue in this repo"]
    plan["The maintainer weighs it"]
    release["Release and answer<br/>on the issue"]
    again["Update the plugin,<br/>use the skill again"]
    close["Close issue"]

    run -- "/fullstack-skills:feedback<br/>[feedback] or [idea]" --> issue
    issue --> plan
    plan -- "do" --> release
    plan -- "don't do, or<br/>the result is a pass" --> close
    release -- "already shown to work" --> close
    release -- "needs a real run" --> again
    again -- "/fullstack-skills:feedback<br/>[result]" --> issue
```

- **Type `/fullstack-skills:feedback`** in the project you are working in. The other skills point you there when something
  had to be improvised or corrected. Nothing is posted until you have read and approved the exact text.
- **The issue is public,** under your own GitHub account. Claude leaves out names of projects, companies and people, and a
  script checks the text for them (Python 3.9 or newer). Read it yourself too: the script doesn't know every name.
- **Did a release change something you asked for?** Update, use the skill again and type
  `/fullstack-skills:feedback result`. "It works" is as useful as "it doesn't".
- You need the GitHub CLI (`gh`) for posting from Claude Code. Without it you get the text to paste into a
  [new issue](https://github.com/RDJV/fullstack-skills/issues/new/choose).

Feedback on `project-agents` goes to that repo through `/project-agents:feedback`.

Found a security problem? Don't open an issue; see [SECURITY.md](SECURITY.md).

## Maintaining

See [docs/MAINTAINING.md](docs/MAINTAINING.md) for processing feedback, releasing a change, testing and adding a skill.

## License

Apache License 2.0. See [LICENSE](LICENSE).

Copyright 2026 Roland Ossevoort. If you redistribute this plugin or build on it, keep the [NOTICE](NOTICE) file with
your version and credit Roland Ossevoort as the original author.

One exception: the files in `fullstack-skills/skills/action-to-script/scripts/` are meant to be copied into your project,
and are available under [MIT-0](https://spdx.org/licenses/MIT-0.html): use them without conditions.
