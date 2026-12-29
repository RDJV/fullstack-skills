# Report format

Fill in every part. Write "none" where there is nothing, so the reader can tell an empty result from a skipped check. Tokens are characters ÷ 4, rounded to tens.

## Startup context: <project>

Scope: <path or whole project> | Date: <date> | Claude Code: <version> | Skill: trim-context <version>

**In short:** a session with <n> subagent runs now pays about <x> tokens at startup, and <y> after all proposals (<z>% less). <The largest saving in one sentence.>

### 1. What loads now

| File | When it loads | Tokens (est.) | Who needs it |
|---|---|---|---|
| `<path>` | every session / when working in that folder / on demand | | |

Sort by when it loads, then by tokens. Put an import directly below the file that imports it. Give skill and agent descriptions one row per folder, and name any that stand out.

Outside this project, reported only: <personal, parent, managed and plugin files with tokens>

Auto memory index: <tokens, or "off"> | MCP tool names and server instructions: <tokens from `/context`, or "not measured">

### 2. What subagents pay

Runs per typical session: <n>, based on <source or assumption>

| Agent | Runs | CLAUDE.md and rules per run | Total | `omitClaudeMd: true`? | Reason |
|---|---|---|---|---|---|
| `<name>` | | | | ready / after P<n> / no / already set | |

### 3. Proposals

| Id | What moves | From | To | Loads after the move | Saved per session | Depends on |
|---|---|---|---|---|---|---|
| P1 | <section> | | | <when; for a glob: number of matching files> | | |

What stays in the root, and why: <one line per section>

Risks: <agents that may miss a moved rule, references that change, moves into another repository>

Procedures for `/fullstack-skills:procedures-to-skills`: <section and tokens, not counted in the totals>

Suggestions that are not moves (removals, rewrites), each with its own id: <S1, …>

### 4. Before and after

| | Now | After all proposals | Difference |
|---|---|---|---|
| Root CLAUDE.md and imports | | | |
| Rules without `paths:` | | | |
| Skill and agent descriptions | | | |
| **Main session at startup** | | | |
| CLAUDE.md and rules across <n> subagent runs | | | |
| **Total per typical session** | | | |
| Extra when working in `<bundle>` (one row per bundle) | | | |

### 5. Diff per file

One block per file, headed by its path and proposal ids. Show new files in full. Don't shorten a diff: the user approves this exact text.

```diff
```

### 6. Your choice

Which proposals should I apply? Name the ids, or say "all". Nothing has been changed yet.

---

## After applying

| | Before | Expected | Measured |
|---|---|---|---|
| Main session at startup | | | |
| Total per typical session | | | |

Applied: <ids> | Not applied: <ids>

Lost lines: <full output, each with the approved id that explains it, or "none">

New lines: <full output, each with its reason>

Still to do: <commits per repository, new session, `/context`>
