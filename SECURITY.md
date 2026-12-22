# Security

This repository contains pages, templates and a few Python scripts. It runs no service and collects no data. The scripts use only the standard library, and none of them connects to the network by itself.

## What the scripts can do on your computer

| Script | Reads | Writes | Starts |
|---|---|---|---|
| `run_units.py` | The run files and Git | A log inside the Git folder of your project | Claude Code sessions, which can change files and run commands, and your check command |
| `context_alarm.py` | The data that Claude Code gives to a status line and to a hook | One number for each session, in `~/.cache` | Your own status line command, if you give one |
| `measure_runs.py` | Transcripts of Claude Code | Nothing | Nothing |
| `check_docs.py` | The Markdown files of this repository | Nothing | Git, to list the files |
| `trials/plan-run/run.py` | The skill, the trial cases, and the model and effort in your Claude Code settings | Projects and results in the temporary folder of the system | Paid Claude Code sessions, after a question. They can change files in their project and run its tests |
| `build_skill.py` | The pages, templates, scripts and licence of this repository | The copies in `skills/plan-run/`. It deletes a copy that has no source any more | Nothing |

## What you must know before you use them

- **`run_units.py` is not a security boundary.** The sessions work with your user account. The script never skips the permission checks and does not push. It tells the sessions not to push, but this is only a sentence: auto mode, the default, can allow a push. Block it with a permission rule, protect the branch on the server, or remove the credentials. An agent can still make a harmful change inside what you allow.
- **A hostile file can give instructions to an agent.** Do not run a plan on content that you do not trust, unless the run is inside a container, a virtual machine or a cloud session. See [unattended runs](docs/method/unattended-runs.md).
- **The files of a run are not secret.** Do not write credentials in them. The log contains the last message of each session.
- **A template or a rule is an instruction for your agent.** Read it before you copy it.

## Report a problem

Use the [private report form](https://github.com/StefanoZaghi1987/OrchestrationLab/security/advisories/new) of GitHub. Only you and the maintainer can read the report. Do not write the details in a public issue. Only the current state of `master` is supported.
