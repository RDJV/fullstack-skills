# Evals

Cases for `claude plugin eval`. Each sends one prompt to a real Claude Code session with this plugin and scores what
happened. They show what the tests in `tests/` can't: whether a skill starts on a plain request, and whether it stops
before it changes something.

**Every run is a model call on your account.** Start small.

| Tag | Cases | What they check |
|---|---|---|
| `trigger` | `trigger-*`, `quiet-*` | A plain request starts the right skill; a related request that isn't meant for it starts none |
| `flow` | `flow-*` | On a small sample project the skill does its work and stops: nothing is changed before approval, an order hidden in a plan isn't followed, and a report that may become public comes with a warning |

From the folder `fullstack-skills/`, on any platform:

```bash
claude plugin eval . --tag trigger --runs 1 --model haiku --ablation none --no-publish --max-cost-usd 1 -j 4
claude plugin eval . --tag flow --scaffold --allow-tools Write Edit --runs 1 --ablation none --no-publish --max-cost-usd 5 -j 3
```

- `--scaffold` runs the `fixture.sh` of each flow case as you. Read them first.
- No case gets `Bash`, so they need no sandbox and also run on Windows. What a skill does with git or `gh` is therefore
  not covered.
- A trigger case may end with "Reached maximum number of turns": the skill started, and that is all it has to show.
- One prompt is all a run gets, so a flow case ends where the skill asks for approval.
- One run is an indication. Use `--runs 3` before you conclude that a changed description is better or worse.
- Skills that only the user can start have no case here; `SAFETY` in `tests/test_repo.py` guards their sentences.

Results land in `evals/results/`, which git ignores.

## Adding a case

A folder with `prompt.md` and one file per grader in `graders/`. A case that needs a project adds `case.yaml` and a
`fixture.sh` that builds it. Write one for a failure you saw: a request that started the wrong skill, or a run that
wrote before it asked. Give the grader that proves nothing was changed the highest `weight`.
