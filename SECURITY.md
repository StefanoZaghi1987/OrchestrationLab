# Security

This repository contains pages, templates and a few scripts and two hooks. It runs no service and collects no data. The Python scripts use only the standard library. Only `run_isolated.py` needs the network, to build its container.

## What the scripts can do on your computer

| Script | Reads | Writes | Starts |
|---|---|---|---|
| `run_units.py` | The run files and Git | A log inside the Git folder of your project | Claude Code sessions, which can change files and run commands, and your check command |
| `run_isolated.py` | The run files and Git | The branch of the run, a log and a folder, all in the Git folder of your project. An image and a boundary with the engine of your choice: Docker or Podman | A boundary in a container, which downloads the base image, system packages and Claude Code, and runs `run_units.py` |
| `hooks/context-alarm.mjs` in the skill | The size of the context, after each tool call | Nothing. It sends one message to Claude | Nothing |
| `hooks/compaction-defence.mjs` in the skill | The transcript at a compaction, the state files of `docs/runs/*/` and the run briefs that they name, and `.git/HEAD` (or the `HEAD` of the Git folder that a worktree names) | Nothing | Nothing |
| `measure_runs.py` | Transcripts of Claude Code | Nothing | Nothing |
| `check_docs.py` | The Markdown files of this repository | Nothing | Git, to list the files |
| `trials/plan-run/run.py` | The skill, the trial cases, and the model and effort in your Claude Code settings | Projects and results in the temporary folder of the system | Paid Claude Code sessions, after a question. They can change files in their project and run its tests |
| `build_skill.py` | The pages, templates, scripts and licence of this repository | The copies in `skills/plan-run/`. It deletes a copy that has no source any more | Nothing |

## What you must know before you use them

- **`run_units.py` is not a security boundary.** The sessions work with your user account. The script never skips the permission checks and does not push. It forbids a push with a sentence and a permission rule, and another form of the command can avoid the rule. Protect the branch on the server, or remove the credentials. An agent can still make a harmful change inside what you allow.
- **`run_isolated.py` is a boundary with known openings.** The agent cannot reach your files, your Git login or other addresses. It can read the Claude login of the run, and send data to the model and to each name that you allow. It can also print the login: then the login is in the log of the run and in the log of the engine. A container shares the kernel with its host, so for hostile code use a virtual machine. The boundary does not make the new code safe: review it before you run it on your computer. If your project keeps its Git hooks in a folder of the project, review them first: your next Git command can run them.
- **With an engine on another computer,** a copy of the branch is on that computer until the boundary is removed, and the login is in the memory of that computer during the run. During the preparation the network is open and the commands of the project run, so do not expose the engine on a TCP port without TLS. Use an encrypted connection: `ssh://`, or `tcp://` with TLS. With `tcp://` and no TLS, the login and the branch travel unencrypted. [What is not covered](docs/specs/isolated-run.md#what-is-not-covered) has the details.
- **A hostile file can give instructions to an agent.** Do not run a plan on content that you do not trust, unless the run is inside a container, a virtual machine or a cloud session. See [unattended runs](docs/method/unattended-runs.md).
- **The files of a run are not secret.** Do not write credentials in them. The log contains the last message of each session.
- **A template or a rule is an instruction for your agent.** Read it before you copy it.

## Report a problem

Use the [private report form](https://github.com/StefanoZaghi1987/OrchestrationLab/security/advisories/new) of GitHub. Only you and the maintainer can read the report. Do not write the details in a public issue. Only the latest release and the current state of `master` are supported.
