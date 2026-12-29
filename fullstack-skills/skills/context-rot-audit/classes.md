# Classes

The names in the examples are made up.

## STALE

The instruction refers to something that no longer exists or has changed: a path, command, version, class, tool or way of working.

**Example:** `CLAUDE.md` says "Run `npm run test:unit` before you commit". `package.json` has no `test:unit` script; the history shows it was renamed to `test`.

**Not STALE:** a reference you could not find but that may exist outside the repository. That is UNSURE.

## DUPLICATE

The same instruction is given in more than one place, in the same or different words, to the same reader. Name the copy that should stay: the one in the narrowest place that still reaches everyone who needs it. If both reach the same readers, keep the more precise one.

**Example:** `CLAUDE.md` says "Use UTC for all timestamps" and `.claude/rules/dates.md`, which loads in every session, says "Store and compare times in UTC, never in local time". Keep the rule file; it is more precise.

**Not DUPLICATE:** the same rule in two agent prompts, if neither agent gets it any other way.

## CONFLICT

Two instructions apply to the same situation and cannot both be followed. Give both locations.

**Example:** `CLAUDE.md` says "Never commit without asking", and the `release` skill says "Commit the changelog and continue without asking".

**Not CONFLICT:** an exception that says it is one, such as "In `legacy/`, use callbacks instead of promises".

## NOISE

Text that does not change what a model does: logs, old examples, history, or explanation without a consequence. Test it by asking what a model would do differently without the passage. If the answer is nothing, it is NOISE.

**Example:** "In March we moved from Jenkins to GitHub Actions after three failed releases." The workflow files already show what is used now.

**Not NOISE:** the reason behind a rule, because it helps a model apply the rule to cases the rule does not mention; or an example that shows a required output format.

## UNSURE

Something looks odd, but you cannot prove that it is wrong. State what you doubt and what would settle it. Never delete it; ask the user.

**Example:** an agent prompt says "Keep responses under 2 MB because of the gateway". Nothing in the repository configures a gateway, but it may be managed elsewhere. Someone who knows the infrastructure can settle it.

**Not UNSURE:** something you have not searched for yet. Search first.
