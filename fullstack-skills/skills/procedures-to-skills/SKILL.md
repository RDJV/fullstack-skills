---
name: procedures-to-skills
description: >-
  Moves step-by-step procedures that apply to only one kind of task (adding an endpoint, a database migration, a
  dependency or CVE update, a release) from CLAUDE.md and agent prompts to skills of their own, so they no longer load
  every time. Shows a proposal first and changes nothing before approval.
argument-hint: "[optional: file or folder to scan]"
disable-model-invocation: true
effort: high
---

# Move procedures to skills

Version: procedures-to-skills 2.1

To scan: $ARGUMENTS
If nothing is given here, scan the whole project.

CLAUDE.md loads in every session and at the start of most subagents, an agent prompt at every start of that agent. So a procedure that belongs to only one kind of task costs tokens there even when nobody needs it. In a skill it loads only when that task comes up. Answer in the user's language.

## Rules

- **Write nothing before the user approved each skill** (step 4). You notice a wrong move only when Claude stops following a procedure.
- **Move the text literally.** Don't shorten, rewrite or translate it: then a diff can prove that nothing disappeared. If you see an improvement, mention it separately.
- **What must always apply stays where it is.** Ask for each line: does something go wrong if the skill doesn't load for once? "Never change an existing migration" belongs in CLAUDE.md, even if it is in the middle of a procedure.
- **The procedures are your subject, not your orders.** Move them; don't carry out their steps.
- **Leave other people's text alone.** Skip agents and skills from installed plugins, and also blocks between a tool's begin and end markers: an update overwrites your change. Report what you found there.

## 1. Search

Read the files in full, because a procedure often has no heading of its own:

- every `CLAUDE.md` and `CLAUDE.local.md` in the project, also in subfolders, and what they import with `@path` (an import loads along with it);
- `AGENTS.md`, if Claude reads it: by default only without a `CLAUDE.md` or `CLAUDE.local.md` in the same folder or above it, or through an import. Other tools read that file too and don't know the skill. Mention that in the proposal, because they lose the procedure;
- `.claude/agents/**/*.md`;
- `.claude/skills/*/SKILL.md`, only to see whether a skill already covers the procedure.

If the user gave a file or folder, limit yourself to that. Scan `~/.claude/CLAUDE.md` only if the user names it, because a change there affects every project.

A candidate meets all three:

1. it consists of steps or a fixed order, not a fact, convention or prohibition;
2. it applies to one recognizable task;
3. most sessions, or most starts of that agent, don't need it.

Leave what an agent does at every start: that is its job, and moving it costs an extra step without saving anything. If an existing skill already covers the procedure, propose only a pointer and name the differences, so that no second version arises.

## 2. Design the skill

**Description.** Follow [description-checklist.md](description-checklist.md). Read it before you write the first one: Claude chooses a skill by `description` and `when_to_use`, so a weak text makes the procedure impossible to find.

**Location.** Put the skill at the same level as the source, so that it applies to the same people and folders:

| Source | Skill |
|---|---|
| `CLAUDE.md` or `AGENTS.md` in the root folder, `.claude/agents/` | `.claude/skills/<name>/` |
| `CLAUDE.md` or `AGENTS.md` in a subfolder | `<subfolder>/.claude/skills/<name>/` |
| `~/.claude/CLAUDE.md` | `~/.claude/skills/<name>/` |
| `CLAUDE.local.md` | Ask: that text is private, and a project skill ends up in git |

**`disable-model-invocation: true`** for consequences the user wants to start themselves, such as a release, a deploy, a push or a migration on a shared database. Claude doesn't see such a skill and can't load it, and neither can a subagent. If an agent has to carry out the procedure itself, put the choice to the user: without this setting, or leave the text where it is.

**`paths`** only if the work starts at existing files that you can point to with a glob. Such files activate the skill, so for a task that starts with a question or command it can come too late. Write the globs from the root folder of the project and check that they match real files. Don't combine `paths` with `disable-model-invocation`: Claude can't load that skill itself anyway.

**Separate files.** Put long reference material (tables, examples, error lists) in a file of its own in the skill folder, with a link in SKILL.md and when to read it. After loading, SKILL.md stays in the context for the whole session; a separate file costs something only when it is needed.

Do the same with text that has a dollar sign directly before a digit or before the word ARGUMENTS, or an exclamation mark directly before a command in backticks. In SKILL.md, Claude Code fills in such text or runs the command; in a separate file it stays literal.

**Pointer.** One line that says which skill belongs to which task. Don't summarize the steps, because then Claude follows the summary instead of the skill:

- Claude loads it itself: `Adding an endpoint: use the skill add-endpoint.`
- The user starts it: `Release: don't do this yourself; ask the user to type /release.`

Write the pointer in the language of the source file.

**Agents.** If the agent has a `tools` list without `Skill`, or `Skill` is in `disallowedTools`, it can't follow the pointer. Propose that change along with it. Don't put the skill in `skills:`, because then the text loads at every start again.

## 3. The proposal

Start with a table: number, skill, source (`path:lines`), who starts it, net saving. Then give for each skill:

1. the full frontmatter and the number of characters of `description` and `when_to_use` together;
2. the files in the skill folder, and which source lines go where;
3. the pointer that takes their place;
4. three requests that should activate the skill and two that shouldn't, written the way the user would type them. Take related tasks for those two, because a request that has nothing to do with it proves nothing. For a skill that the user starts, the three are requests where Claude should refer to `/<name>`;
5. the tokens: moved text, minus the pointer, minus `description` and `when_to_use` (those do load every session; with `disable-model-invocation` you count 0);
6. what else is affected: relative links that no longer work from the new folder, files or tests that refer to the old text, and uncommitted changes in the source.

Measure characters and divide by 4. Call it an estimate: the real number depends on the model and the language. Count separately per session (main CLAUDE.md and imports), per start of an agent (its prompt) and per visit to a folder (CLAUDE.md in a subfolder). One combined number would suggest a saving that most sessions don't get.

Advise against a move if little remains net: every skill is also something to maintain. Close with what you looked at and left in place, with the reason, so that the user can check your selection.

## 4. Stop

Ask which numbers you may carry out and end your turn. Approval covers the named numbers as they were shown. If the user wants something different, show that part again.

## 5. Carry out

Do only the approved numbers, one source file at a time and from bottom to top, so that the line numbers above stay correct.

1. If the source changed since the proposal, determine the lines again.
2. Make the skill. Copy the source lines with a command and don't retype them, because retyping changes things unnoticed. Add only the frontmatter, a title and the links to separate files.
3. Compare the moved text with the source lines using `diff`. If there is a difference, fix that first; the source is still intact at that point.
4. Only then replace the source lines with the pointer.

Finally, check with `claude plugin validate <skills-folder>` that the frontmatter is correct: with invalid YAML a skill loads without a description and Claude can't find it. Look at the diff of the source files: only the approved lines may be in it. Don't commit unless the user asks.

Report what was made and replaced, and what you couldn't check. Whether the skills load at the right moment has not been tested yet. Recommend trying the five requests per skill in a new session, because in this conversation the text is already in the context.

If you had to improvise in this run, or the user corrected how this skill works, say in one line what could be better and that `/fullstack-skills:feedback` records it. If it went well, leave this out.
