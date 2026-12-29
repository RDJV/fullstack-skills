# Measures, in the order to judge them

Per measure: what to find out first, where the estimate comes from, and what goes wrong. Facts about GitHub were checked in December 2026; check them again.

## How GitHub counts

- The allowance is an amount of money per month for the whole account, and every kind of runner has its own price per minute ([product billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [prices](https://docs.github.com/en/billing/reference/actions-runner-pricing)). So compare dollars when there is more than one operating system.
- Every job is rounded up to a whole minute, and every attempt counts.
- Free: standard runners in public repositories, Dependabot's own jobs, Pages, and self-hosted runners. A charge for self-hosted runners was announced in December 2025 and postponed, not withdrawn. The project's own workflow on a pull request by Dependabot is counted like any other in the measurement.
- Artifacts keep using GitHub's storage, also from a runner of your own.

## 1. Remove double work

**The usual case:** the same tests in the pull request and again on `main` after the merge. The column `push` of the measurement is the most this can save.

Find out what depends on the run on `main` before you propose anything:

| It may supply | Where to look |
|---|---|
| A baseline to compare with | Does it come from an artifact or cache of a run, or from a checkout of the base branch? Only the first needs the run |
| Caches | A cache made in a pull request can only be used by that pull request; pull requests can use those of `main`. Without a run on `main` that saves them, every pull request starts cold. Unused caches expire |
| Artifacts, evidence, attestations, SBOMs | Who reads them, per commit or per release, and for how long? An audit trail per commit on `main` may be a requirement |
| Deployment or release | `needs`, `workflow_run`, environments, tags, badges |
| New advisories | A scan can find something today that it didn't find yesterday |

**What you give up:** a pull request is tested together with `main` as it was then. Two pull requests that each pass can break `main` together. This matters less if a branch must be up to date before merging, and more if people push to `main` directly. Check that in the history.

**Let the history decide.** For each merge on `main`, compare its tree with that of the head of the pull request (`git rev-parse <commit>^{tree}`). Equal means that the run on `main` tested the same files again. Then look at the runs on `main` that turned red with equal trees: was the pull request red too, or did the second run find something, such as an unstable test?

Options, from no loss to most saving:

1. **Skip only what was already tested.** Compare the tree of the commit on `main` (`git rev-parse HEAD^{tree}`) with the tree that the pull request run tested and recorded. Equal means the same files. Everything else runs in full, also when the comparison itself fails.
2. **Keep the light jobs on `main`,** and run the heavy ones there on a schedule and by hand (`workflow_dispatch`). A break then shows up at the next scheduled run at the latest.
3. **No tests on `main`.** Only if every change comes through a pull request that is up to date.

Look for double work inside one run too: the same build in three jobs, or the same installation in a job that hardly uses it.

## 2. Skip heavy jobs when only documentation changed

The measurement estimates this per job and event with `--docs-only`. It overlaps with measure 1, so count only what is left. A run at an early commit is judged by all files of the final pull request, so the real number can be a bit higher.

- **Put the condition on the job, not a path filter on the workflow.** A workflow that doesn't start leaves its required checks pending, and that blocks the merge. A job skipped by a condition reports success ([troubleshooting](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)).
- **When in doubt, run.** The step that lists the changed files can fail. Write the condition so that a failure or an empty answer starts the jobs: test for `docs_only != 'true'`, with `!cancelled()` in front, and never for `code == 'true'`.
- **That step costs a job of its own,** so at least one minute per run. Put it in a light job that runs anyway, or on the cheapest runner.
- **Is it really documentation?** Judge it per job: a unit test may read the README or the instructions for agents, while the end-to-end test doesn't. Prompts, templates, fixtures, licenses and pages that the build includes are often Markdown. Search the build and the tests for them, and list exactly which paths count.
- **Keep running** what looks at documentation or at everything: secret scan, link check, policy, privacy patterns.
- **A final job that collects results** may go red because a report is missing, or green although something was skipped by mistake. It may accept `skipped` only if the change was judged to be documentation only. If that job has tests or a register of its own, changing it is a change to a control: name it as part of the price.

## 3. Stop, cache and combine

- **Cancel older runs** of the same pull request with `concurrency` and `cancel-in-progress`. The measurement shows what is still wasted. Don't cancel runs on `main`, of a deployment or of a release.
- **Cache** what is downloaded or built every time. Compare the time of the step with and without a hit first, because restoring takes time as well. Never cache something that a check has to produce fresh.
- **Combine jobs** where the column "lost to rounding" is large: many short jobs with the same setup. The price: one job finds less at once, runs longer and shows one check instead of three. Required checks refer to job names.
- **Shorten the setup:** a shallow checkout, only the browser or tool that is needed, no full installation for a job that runs one script.
- **The cheapest runner for light jobs.** `ubuntu-slim` costs about a third of a standard Linux runner, but has one processor, few tools and no Docker-in-Docker. Suited to labels, comments and a job that only reads results.
- **Schedules:** does anyone read the result of every run? Less often is a choice for the user.
- **Update bots:** group updates into one pull request, and limit how many are open at once.

## 4. Windows and macOS only where needed

They cost more per minute than Linux; macOS about ten times as much. Find out which failures they ever caught that Linux didn't: search the history for runs in which only that job was red.

- Run them only when files change that behave differently there, plus on a schedule and before a release.
- Run the whole matrix on `main` or on a schedule, and one combination in the pull request.
- Say which platform is no longer tested before a merge. If the product promises that platform, advise against it, or move the job to a runner of your own.

## 5. A runner of your own

For what is left after 1 to 4, in private repositories only. **Compare it with 1 and 2.** Jobs that move cost no minutes any more, so skipping them saves only time on the user's computer. If 1 or 2 would weaken a control or its tests, show the user a set with only the runner next to a set without it.

It saves all minutes of the jobs that move, and costs setup, maintenance, electricity, and a computer that has to be on. See [runner.md](runner.md). macOS jobs need a Mac.

Judge per job: does it get secrets, does it deploy, does it need Docker or root, and how long does it take? Leave jobs with deployment rights or release keys on GitHub's runners. Moving the longest jobs gives most of the saving; a job of half a minute isn't worth a risk.
