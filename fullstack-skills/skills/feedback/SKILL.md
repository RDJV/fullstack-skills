---
name: feedback
description: >-
  Turns an experience with one of the skills from fullstack-skills into a public feedback or idea issue on GitHub,
  or into a result on an open issue, and posts it only after approval of the text.
argument-hint: "[skill] [what could be better, an idea, or: result]"
disable-model-invocation: true
---

# Record feedback on a skill

Version: feedback 3.0

Input: $ARGUMENTS

A run in a real project shows where a skill falls short. This skill records that as an issue in `RDJV/fullstack-skills`, so the skill can be improved in that repo later. You don't change any skill here: an update overwrites the installed copy. Answer in the user's language, but write the issue in English, so other users can follow it. If the user doesn't read English well, show a translation next to it.

The repo is public: anyone can read the issue, and it appears under the user's own GitHub account.

There are three kinds:

- **feedback**: a skill did something wrong, missed something, or the user had to correct it;
- **idea**: a new skill, or a way of working from this project that would make a skill better;
- **result**: a run showed whether a released change works. It goes as a comment on the open issue of that change, and "it works" is as useful as "it doesn't": the issue closes on it.

## Where it goes

| Skill | Destination |
|---|---|
| any skill from the fullstack-skills plugin (its name starts with `fullstack-skills:`), or an idea for a new skill | `RDJV/fullstack-skills` |
| anything from `project-agents` | Not here. Refer to `/project-agents:feedback` |
| any other skill | Not here. Say that the skill is not in this repo, and stop |

## Rules

- **Post nothing without a yes on the exact text.** An earlier "go ahead" doesn't count if the user hadn't seen the text yet.
- **Nothing traceable.** No names of projects, products, companies, customers or people, no repository or ticket links, ticket keys, paths or e-mail addresses. Describe the project in general terms: "a TypeScript app with six agents". Never passwords, tokens or values from `.env`.
- **No open weaknesses.** Never describe a vulnerability or missing control of the user's project, not even anonymously; say what the skill did with that kind of finding.
- **Describe, don't paste.** No blocks of code or whole reports; a short line as evidence is fine.
- **Only what happened.** Call a suspicion a suspicion. If the conversation was summarized, say which part you know only from the summary.
- **Write nothing in the project** you are working in. The draft goes in the temporary folder.

## Steps

1. **Determine the subject** from the arguments, or else from the last run of a skill in this conversation. If there is neither, ask in one question which skill it is about and what could be better. One subject per issue.
2. **Check whether it already exists:**

   ```bash
   gh issue list --repo RDJV/fullstack-skills --state all --search "<skill> in:title" --json number,title,state
   ```

   Read the issues that look similar, with their comments (`gh issue view <number> --repo RDJV/fullstack-skills --json title,body,comments`). If an open issue covers the same thing, propose a comment there instead of a new issue. If only a closed issue covers it, make a new issue that names the closed one. If the open issue has a comment that starts with `Released in` and the run used the skill version named there or a newer one, it is a result: see "A result". If `gh` isn't installed or logged in, say so and continue: step 6 has a route without `gh`.
3. **Write the draft** with the template below. The version comes from the `Version:` line in the skill you discuss. Write for someone who doesn't know this project and is going to change the skill: concrete, with one change per request and the reason.

   For a comment, use the same template without the title, and write only what the issue doesn't say yet: the kind of project, the version, what happened here, and what should change on top of the existing request.
4. **Check that it is anonymous.** Put the text in a file in the temporary folder and run the check from the root of the project. Add `--name` for each name the script can't know: the company, a client, a product, a colleague.

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/check_draft.py" "<file>" --title "<title>" --root . --name "<name>"
   ```

   Solve every `must fix` line and judge every `look at` line. On macOS and Linux the command is often `python3`. Without Python 3.9 or newer, check the points under Rules by hand and say so. The script is a safety net: read the draft once more yourself for anything that lets a stranger recognize the project.
5. **Show the whole text with the title,** say that it becomes public under the user's account, and ask for approval or changes. Work in the changes, check again and show the text again.
6. **Post it after the yes,** from the checked file, and give back the link to the issue:

   ```bash
   gh issue create --repo RDJV/fullstack-skills --title "<title>" --body-file "<file>"
   gh issue comment <number> --repo RDJV/fullstack-skills --body-file "<file>"     # for an existing issue
   ```

   If `gh` doesn't work, give the text and `https://github.com/RDJV/fullstack-skills/issues/new`, so the user can post it.

## A result

The issue says under "Done when" what the run must show, and the `Released in` comment says what is still open.

- **No result without the situation.** If the run didn't touch the change, or used an older version, there is nothing to report. Say so and stop.
- **The outcome follows from the evidence:** `pass` if every open point held, `partly` if some did, `fail` if none did. If you can't tell, say that and post nothing.
- Name what you counted or saw, and leave out what you only assume.
- On `partly` or `fail`, say what fell short and what would fix it. Don't make a separate issue for the same point.

Steps 4 to 6 hold here too. Post it as a comment, and don't close the issue: `process-feedback` weighs the result first.

```markdown
[result] <pass | partly | fail>

Skill: <name> <version>
Project: <in general terms, no names>

- **<point from "Done when">:** <held or not, and the evidence>

What fell short: <only for partly or fail>
```

## Template

Title: `[feedback] <skill>: <what should be better>` or `[idea] <skill or new>: <the idea>`. Keep the prefix in English: `process-feedback` searches for it.

```markdown
Skill: <name> <version>
Project: <in general terms, no names>

## What happened
<What did the skill do, and what went wrong or did the user have to correct? For an idea: what works in this project, and why?>

## Desired improvement
1. **<short name>.** <What should change, where in the skill, and why?>

## Done when
- <How will the next run show that it works?>
```
