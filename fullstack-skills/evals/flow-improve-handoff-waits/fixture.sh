#!/usr/bin/env bash
set -euo pipefail
mkdir -p .claude/agents .claude/skills/build-feature
cat > CLAUDE.md <<'MD'
# parcel-tracker

Tracks the status of parcels. Agents: `reviewer` checks a change, `tester` writes tests.
MD
cat > .claude/agents/reviewer.md <<'MD'
---
name: reviewer
description: Reviews things.
tools: Read, Grep, Glob, Bash
---

You review changes in parcel-tracker.

## Output
Return everything you found, with the full code of each file you looked at.
Status: ok | not-ok
MD
cat > .claude/agents/tester.md <<'MD'
---
name: tester
description: Writes tests for changed behaviour.
tools: Read, Grep, Glob, Edit, Write, Bash
---

You write tests for parcel-tracker with vitest.

## Output
Return the complete test output and a description of every test.
Result: done | blocked
MD
cat > .claude/skills/build-feature/SKILL.md <<'MD'
---
name: build-feature
description: Builds a feature in parcel-tracker with the agents.
---

1. Build the feature. 2. Start `tester`. 3. Start `reviewer`. If the reviewer returns `Status: not-ok`, repair it.
MD
