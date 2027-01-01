# A runner on your own computer

For private repositories, on Windows 11 with WSL 2. On another system, keep the requirements and proofs, and work out the environment for that system.

This file holds requirements and proofs, not a finished installation: the scripts are written and proven on the computer where they run. Facts were checked in December 2026; look them up again.

## What it has to withstand

A job runs code from a pull request and from every dependency it installs. Assume that one day a dependency is malicious. It may then waste that one job, and must not reach the user's files, logins, containers, databases or home network.

| Requirement | Why |
|---|---|
| The repository is private, checked **before every job** | GitHub [advises against](https://docs.github.com/en/actions/reference/security/secure-use) runners of your own for public repositories. A repository can become public later |
| One runner per repository, with its own label | A job from another project can't end up there |
| Every runner takes one job and is then gone | Nothing of one job reaches the next |
| No personal login, SSH key, Windows drive or Windows program inside | That is what an attacker is after |
| Jobs run without root or administrator rights | Root in WSL can mount the Windows drives again, whatever the settings say |
| Never the socket of Docker Desktop | It gives control over all containers, and through them over files |
| No access to the computer's own ports or the home network | See "Network" |
| Limits on memory, processors, disk, duration and jobs at once | The user is working on the same computer |
| Every job sees its work directory at the same absolute path, whichever place it runs in | Reports and artifacts can hold absolute paths, and a later job reads them. GitHub's runners do this too |

Anyone who can open a pull request can change the workflow, including `runs-on`. So the protection has to be in the runner, not in the workflow. Look who has access to the repository and whether workflows from forks are allowed.

## The controller

A small script on the Windows side, outside the environment of the jobs. For each job it:

1. asks GitHub whether the repository is still private, and stops with a clear message if it isn't or if there is no answer;
2. makes a clean environment;
3. requests a just-in-time configuration for one runner (`POST /repos/{owner}/{repo}/actions/runners/generate-jitconfig`) with the label. Such a runner does at most one job and is then removed;
4. passes that configuration to the environment through standard input or an environment variable. It is a secret: not in a file, a log, an argument that others can see, or the chat;
5. waits for the end, with a maximum duration, and cleans up, also after a failure.

The login that can register runners stays with the controller. The environment never sees it. Prefer a token for only this repository with only the permission it needs; look up which one that is.

Start it by hand at first. Starting it automatically at logon is a separate question to the user.

**Download the runner** from the releases of `actions/runner`, and compare the SHA-256 with the one in the release notes before unpacking. Stop if they differ. Turn off automatic updates only if the controller installs new versions itself: GitHub gives no more jobs to a runner that is too far behind.

## Linux jobs: a separate WSL environment

**Look at the disk first,** before you propose a place and a number of jobs at once. In PowerShell, for the drive where the distribution will live: `Get-Partition -DriveLetter <letter> | Get-Disk | Get-PhysicalDisk | Select-Object MediaType`. If it says `Unspecified`, ask the user. Choose an SSD from the start (`--location` with `wsl --install`), because moving a distribution later can need a `wsl --shutdown`. If there is only a hard disk, advise one job at a time: with more, database and browser tests can run into their time limits.

Never the user's daily distribution. Install a second one under its own name (`wsl --install <distribution> --name <name> --no-launch`; check with `wsl --help` that `--name` exists), as close as possible to the image the jobs use now.

- `/etc/wsl.conf`: `[automount] enabled=false` and `mountFsTab=false`, `[interop] enabled=false` and `appendWindowsPath=false`, `[user] default=<runner>`, `[boot] systemd=true`.
- The runner's user has no `sudo` and isn't in a `docker` group with a root daemon behind it.
- Docker Desktop → Settings → Resources → WSL integration: off for this distribution.
- `/mnt/wsl` is shared by all distributions, and Docker Desktop uses it. Hide it from the jobs.
- If jobs have separate work directories, mount each one on the same fixed path, in a mount namespace of the job itself.
- Install in advance, as root, everything for which jobs now use root, such as the system packages of browsers. A step like `--with-deps` then has to go or become conditional. List the tools that the jobs expect from GitHub's image and compare them.

### Network

**A separate distribution is not a separate network.** All WSL 2 distributions share one kernel and [one network namespace](https://learn.microsoft.com/en-us/windows/wsl/about). Without more, a job can connect to a database that the user runs in Docker Desktop, and a service on port 5432 clashes with the user's own.

So give every job a network namespace of its own, in which both the job and its Docker run, with a way out to the internet only. RootlessKit, which rootless Docker uses, can make one. Block the addresses of the computer itself, of the WSL machine and of private networks. That also solves port clashes: each job has its own 5432. Don't solve them by only choosing other ports, because the user's services then stay reachable.

### Docker

Give the environment its own [rootless Docker](https://docs.docker.com/engine/security/rootless/), started per job, with its data removed afterwards. Check in advance:

- **cgroup v2:** `stat -fc %T /sys/fs/cgroup` has to say `cgroup2fs`. Otherwise limits on memory and processors are ignored without an error. See "If cgroup v2 is missing".
- **User numbers:** root in a container is the runner's user outside it. `docker run --user "$(id -u)"` with a mounted folder therefore becomes someone else, who can't read or write there. Search the workflows for this; it works on GitHub's runner and fails here.
- **Service containers** need Docker on Linux. GitHub's documentation doesn't mention the rootless variant, so prove it with a real job.
- Overlay networks, AppArmor and some storage drivers don't work, and networking is slower.

### If cgroup v2 is missing

A setting is easy to undo and an update isn't, so look at `wsl --version` first:

| WSL | What to do |
|---|---|
| 2.5.1 or newer | v2 is the default. Look for `cgroups=v1` under `[automount]` in `/etc/wsl.conf` of the runner's distribution |
| 2.0.1 up to 2.5.0 | Set `kernelCommandLine = cgroup_no_v1=all` under `[wsl2]` in `.wslconfig`. Add it to a value that is already there. It applies to every distribution, including Docker Desktop's |
| Older | The setting isn't enough: update |

A change in `.wslconfig` needs `wsl --shutdown`. **That stops every distribution and Docker Desktop with all its containers,** so the user picks the moment. Then check `cgroup2fs` again. Only if it is still missing, propose an update.

**The user runs the update, never you.** `wsl --update` starts an installer that can restart Windows without asking, and unsaved work is then lost. A yes to `wsl --shutdown` doesn't cover it. Prepare it, give the exact commands, and end your turn:

1. Note the current version, and which distributions and containers run. Find out how to go back to that version, and tell the user before they start. If you can't find a way back, say that.
2. Download the MSI of the new version from the releases of `microsoft/WSL` and compare its SHA-256 with the one GitHub shows for that file. Stop if they differ.
3. The user saves all work, picks a moment at which a restart would do no harm, and runs this in PowerShell as administrator: `(Start-Process msiexec -ArgumentList '/i "<path to the MSI>" /norestart' -Wait -PassThru).ExitCode`
4. Read the exit code: 0 is done, **3010 means that a restart is needed and 1641 that a restart has started. Neither is a failure.** `wsl --update` can show them as "update failed". With 3010, the user restarts before you go on.
5. Start every distribution that existed before, and Docker Desktop. If one doesn't start, stop the work on the runner and offer to repair WSL or go back. Never unregister a distribution to repair it: that deletes its data.

### What remains, and the alternative

The kernel is shared with the user's own distributions: a hole in the Linux kernel is a way out. A job has internet access and can send away what it sees, including the source code. Tell the user this before asking for approval.

If a proof fails, or the user finds this too much, advise a virtual machine in Hyper-V (Windows Pro or Enterprise): its own kernel and network, a checkpoint to go back to after every job, and an ordinary Docker inside. It takes a fixed piece of memory and more maintenance. The network still has to be blocked and proven.

## Windows jobs: Windows Sandbox

WSL can't run Windows jobs, and the user's own Windows account may not. [Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/) (Pro, Enterprise and Education) starts as a clean Windows with its own kernel, and forgets everything when it closes: one sandbox per job. The `wsb` command (Windows 11 24H2 or newer) starts, controls and stops it from a script.

- **It starts empty.** Every job installs what GitHub's image has: Git with Bash, PowerShell 7, language tools. Map a folder with checked installers **read-only**, and nothing else of the computer. Measure what this takes per job.
- Switch off sharing of the clipboard, printer, microphone and camera. Set the memory.
- **The network is on by default and reaches the internal network.** Block that from the outside, on the computer, and prove it. Settings inside the sandbox don't count: a job may have administrator rights there.
- Find out how many can run at once, whether it keeps working with the screen locked, and whether the user can still use Windows Sandbox themselves.
- Service containers and container actions don't work on Windows runners, on GitHub's either.

If this doesn't work out, use a Windows virtual machine in Hyper-V with a checkpoint, and mention that it needs its own Windows license. Turning on Sandbox or Hyper-V needs administrator rights and a restart: the user does that.

## Switching and going back

Let one repository variable per operating system decide:

```yaml
runs-on: ${{ github.event.repository.private && vars.CI_LINUX || 'ubuntu-24.04' }}
```

- Without the variable, or in a public repository, the job runs on GitHub's runner. Keep the label that was there as the last value.
- Going back is `gh variable delete CI_LINUX`, without a commit. It applies to new runs. Cancel jobs that are already waiting for the runner and start them again as a whole run.
- This is a convenience and not protection: a pull request can change this line. The controller protects.
- Check that the value is there for every event the workflow uses, and that linters and policies accept an expression here.

**When the computer is off,** jobs wait. After 24 hours GitHub cancels them. There is no automatic fallback, so tell the user to switch the variable before a holiday. Scheduled jobs that should always run are better off on GitHub's runner.

## Proofs before the first real job

Run these from a job in the new place, not from a shell beside it. Show the output per line.

1. **Not reachable:** a port that the user's own services listen on, tried through `127.0.0.1`, the address of the WSL machine, the address of Windows, and the address on the home network; the router; another device. Start a temporary listener of your own for the test instead of using a real database, and show first that it can be reached from outside the job. Otherwise a failed connection proves nothing.
2. **Reachable:** GitHub and the package registries.
3. **Not present:** `/mnt/c`, `/mnt/wsl`, Windows programs, a Docker socket other than its own, SSH keys, a `gh` login, tokens in the environment.
4. **No root:** `sudo -n true` fails, and mounting a drive fails.
5. **Clean:** the first job leaves a file in the home folder, the temporary folder, a Docker volume and an image. The second finds none of them.
6. **Two jobs at once** with the same service port both pass and print the same work directory (`$GITHUB_WORKSPACE`), if more than one may run.
7. **Limits work:** a job that takes too much memory or time is stopped, and the computer stays usable.
8. **The controller refuses** when the repository isn't private. Test this with a simulated answer; never make the repository public for it.
9. **Going back works:** without the variable a job runs on GitHub's runner.
10. **The clock is steady.** For 75 seconds, compare wall-clock time with the monotonic clock every 10 milliseconds, and list every step back with its time and size.

**If the clock steps back more than 5 ms,** report it before any job moves, and let the user choose. Tests that measure a duration with wall-clock time will fail at random here, and not on GitHub's runners. Look for those tests, and for the cause:

- All distributions share one clock, so look in each of them whether `systemd-timesyncd` is active. It works against WSL's own time synchronization; WSL [turns it off from 3.1.0](https://github.com/microsoft/WSL/pull/42427). In an older version the user can turn it off with `sudo systemctl disable --now systemd-timesyncd`, without a `wsl --shutdown`. In the user's own distribution that is their choice. Measure again afterwards.
- Docker Desktop can cause steps of a few milliseconds every 30 seconds. Those stay.
- The other way is in the project: measure durations in tests with a monotonic clock.

## More than one job at once

Start with one. Proof 6 shows that jobs don't get in each other's way, not that the computer can carry them. Advise more only after **three green runs in a row of the project's own workflow** with that number, on the same commit as a run with one. Compare the result and the duration, and look at the waiting time for the disk (`/proc/pressure/io`). One red run that is green with one job at a time means: stay at the lower number.

## Hand over

Write a short instruction where the user wants it, with the exact commands for: starting, stopping (after the current job, and at once), seeing whether it runs, updating the runner and the environment, going back to GitHub's runners, and removing everything. Removing means: delete the variable, stop the controller and take it out of automatic start, remove runners still listed under Settings → Actions → Runners, delete the token, and remove the environment (`wsl --unregister <name>`, which deletes all its data; check the name twice). Check at the end that nothing is left.

Add one warning: **before this repository becomes public, remove the runner first.**
