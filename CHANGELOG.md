# Changelog

This file lists what changed in each release of the package `plan-run`, for the people who use it. The rules for version numbers are in [CONTRIBUTING.md](CONTRIBUTING.md#releases).

## 2.1.0 - 2026-12-30

- **The compaction defence puts the words of the conversation back after every compaction.** Instead of leaving only the summary, a hook of the package adds back the opening message and the later words, word for word, within a cap of 10,000 characters: the opening message at most 4,000 characters, the later words at most 4,000, and the part about an open run at most 2,000. It acts in the main conversation and in a subagent; in a fork it acts the same way, which was not tried. In the main conversation, when exactly one run is open, it also puts back the next step, the questions and the decisions of that run, taken from the files that already exist. The option `compaction_defence` turns it off; it is on after the installation.
- **Claude Code 2.1.333 or later is now the minimum.** The defence reads the summary that the harness hands to a hook at a compaction, and that exchange exists only from this version.
- **A failure of the context alarm changes nothing.** Its registration carries a `.catch`: when the alarm fails, the event comes back, and the result of the tool still stands.
- **What was tried:** the unit tests, with no model called; the proof of 2026-12-30 in headless sessions with the package loaded as a plugin; and the trial of the case `compaction-defence`, once with the defence off and once with it on ([what is tested](docs/specs/compaction-defence.md#what-is-tested)). On a Team or Enterprise login the built-in guard passes over the defence's event, so it does not run there ([the harness page](docs/harnesses/claude-code.md#the-compaction-defence)). Not tried: a fork, an interactive session, a session that is resumed, and the triggers `manual` and `plugin`.
- **The trial case `compaction-defence` is in the kit of the trials:** two compactions at a window of 100,000 tokens, the same case twice, with the defence off and on; its command checks the three messages, the words carried over, the part about the run and the planted rules ([Done when](docs/specs/compaction-defence.md#done-when)).

## 2.0.0 - 2026-12-29

**If a run of 1.0.0 is still open, collect it with the old script before you update.** The name of a boundary, the exchange folder and the Git references under `refs/isolated/` have new forms. The new `--collect` does not read a run that 1.0.0 started: it stops, and says to collect it with the old script.

- **The boundary starts with Docker or with Podman.** Choose with `--engine`; the default stays `docker`.
- **`--version`** sets the version of Claude Code inside the boundary. Without it, the launcher takes the version of the `claude` command on your computer.
- **The login of the run travels on one stream** into the boundary and rests in a folder in memory. It is in no command line, in no setting of the engine, and in no file that stays when the run starts.
- **What was tried:** the test with a real engine passes with Docker on Windows, and in CI on Ubuntu with Docker and with Podman. Not tried: an engine on another computer, a start from WSL, from a remote server or from inside a development container, macOS, a network with IPv6, a real session inside the boundary (every try is a dry run: no model is called), and a whole night. [What is tested](docs/specs/isolated-run.md#what-is-tested) says what the tries cover.
- **The page of the harness takes a first user by the hand:** what to install, a dry run first, what the messages mean, and what to do in the morning ([Claude Code](docs/harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy)).

## 1.0.0 - 2026-12-23

First release.

- **Skill `plan-run`:** a preflight before the run, a way to continue an open run, and a debrief after it.
- **Context alarm:** tells Claude once that the context has passed a limit. It is on after the installation.
- **`run_units.py`:** builds the units of a plan in new sessions, by unit, by group or from a backlog, with a check after each session.
- **`run_isolated.py`:** does the same in a container with a closed network.
- **`measure_runs.py`:** counts tokens and time of past sessions.
- **Method, harness page and templates:** the pages that the skill reads.

**Known limits:** the skill was not used on a real plan yet, and its released text was not tried in full ([results](trials/plan-run/results.md#limits)). No real session ran inside the container.
