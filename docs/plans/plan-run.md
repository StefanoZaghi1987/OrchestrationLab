# Plan: build the skill `plan-run`

**Status:** approved, in progress. **Run:** [state](../runs/plan-run/state.md). **Specification:** [docs/specs/plan-run.md](../specs/plan-run.md). This file is deleted when the work is finished.

**Goal:** a skill that works from a copy of its folder alone and passes the trial cases of the specification.

**Start condition:** the [first real job](../roadmap.md#next-steps) is finished, and its problems are corrected in the method, the templates and the specification. The proof is the roadmap, which shows step 1 as done.

**Not included:** new functions of the scripts, pages for other harnesses, comparison of run shapes on real work.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Builder | none | `tools/build_skill.py`, `tests/test_build_skill.py`, `SECURITY.md`, `.github/workflows/check.yml`; a present script or its test, if it fails on macOS | `python -m unittest tests.test_build_skill` |
| 2. Skill text | 1 | `skills/plan-run/**`, `tests/test_skill.py`, `AGENTS.md`, `CONTRIBUTING.md` | `python tools/build_skill.py --check`, all tests, `python tools/check_docs.py` |
| 3. Trial kit | 2 | `trials/plan-run/run.py`, `trials/plan-run/cases/**`, `trials/plan-run/README.md`, `tests/test_trials.py`, `SECURITY.md`, `AGENTS.md`, `docs/README.md` | `python -m unittest tests.test_trials`, `python tools/check_docs.py` |
| 4. Trials and corrections | 3 | `trials/plan-run/**`, `tests/test_trials.py`; if a case fails, also `docs/method/`, `templates/`, `SKILL.md` and `skills/plan-run/references/**` | Every case passes, with the repetitions of [the specification](../specs/plan-run.md#tests) after a failure; `python tools/build_skill.py --check`, all tests, `python tools/check_docs.py` |
| 5. Publish | 4 | `README.md`, `docs/README.md`, `docs/roadmap.md`, `docs/specs/plan-run.md`, this file | All checks, then a read as a new user |

## Before unit 1: test of the trial method

Done on 2026-12-22 with Claude Code 2.1.356 on Windows, for about 0.01 USD. It asked which options isolate a session and keep the login, if a second message reaches the same session, and if the cost limit includes the later messages. The answers are in [unit 3](#unit-3-trial-kit).

## Unit 1: builder

`python tools/build_skill.py [--check]`

- `render(root) -> dict[str, str]` returns every generated file: its path relative to `skills/plan-run/`, and its text. `main(arguments) -> int` writes or compares. Exit code: 0 done or equal, 1 different.
- Sources: all `.md` files directly in `docs/method/`, `docs/harnesses/` and `templates/`. They go to `references/method/`, `references/harnesses/` and `references/templates/`. `agent-rule.md` is left out: it is for projects without the skill.
- Scripts: `run_units.py`, `context_alarm.py` and `measure_runs.py` go from `tools/` to `scripts/`, without a change. `LICENSE` goes to the folder of the skill, also without a change.
- In the pages, `<path to OrchestrationLab>/tools/` becomes `<path to this skill>/scripts/`, also inside code. If a page still contains `<path to OrchestrationLab>` after that, the build stops.
- A relative link to a copied file becomes the relative path to its copy and keeps its anchor. Any other relative link becomes `https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/<path>`, also with its anchor. External links and anchors alone stay the same. Links inside code are not changed.
- A link to a file that does not exist stops the build with the names of the file and the link.
- The build deletes `.md` files in the three generated folders, and `.py` files in `scripts/`, that have no source any more. `--check` reports them, and also missing and changed files. It writes nothing.

Tests: both kinds of link, with and without anchor; a link inside a code block; a command path; a missing target; a changed, missing and old copy; a second build that changes nothing.

`SECURITY.md` gets a row for `build_skill.py`. CI also runs on macOS, with Python 3.9 and 3.14, so that a problem in the present scripts appears early.

## Unit 2: skill text

`SKILL.md` has fewer than 200 lines and only the fields `name` and `description`. It holds the way to call the skill, the steps of both modes, the rules P1–P9 and D1–D5 in the form of instructions, and says which reference to read at which step. It does not repeat the pages.

`tests/test_skill.py` checks the fields, the length, the folder name, that no harness is named (the names are the titles of the pages in `docs/harnesses/`, without the index), that the copies equal the output of `render`, that no relative link in the skill leaves `skills/plan-run/`, and that each script answers `--help` from a copy of the folder. It also installs a copy in a sample project with a space in its path, and does a dry run of the start command with a simulated harness. CI runs this on Windows, Linux and macOS. `AGENTS.md` gets a row for `skills/` and the exception for generated copies. If a copy is old, the message of the test names the repair command, `python tools/build_skill.py`. `AGENTS.md` and `CONTRIBUTING.md` say: "After a change in `docs/method/`, `docs/harnesses/`, `templates/` or a copied script, run `python tools/build_skill.py`."

## Unit 3: trial kit

`python trials/plan-run/run.py --case NAME [--times N] [--dry-run] [--yes]`

- Each case is a folder with a small project, numbered messages (`message-1.txt`, `message-2.txt`, ...) and `expected.md`. The script sends the messages in order in the same session. `expected.md` names the rules that the case must show, and a table in the README shows that each rule P1–P9 and D1–D5 has a case.
- A case can define ordered commits: a base, then one for each unit. The script creates them and writes the real hashes into the run brief and the state file, and commits both files last, so that the project has no uncommitted change. The debrief cases need this history.
- There is one case for each row of the test table in the specification: 13 cases. The default of `--times` is 1.
- For each repetition, the script copies the project to a new temporary folder, starts a Git repository, and copies only `skills/plan-run/` into it, as `.claude/skills/plan-run/`. The first commit contains the skill, so the project has no uncommitted change. Then it starts a fresh headless session with limits on turns and cost.
- Settings: the project's own files and the skill only, so that the personal configuration of the user does not change the result. [The test before unit 1](#before-unit-1-test-of-the-trial-method) gave these answers:
  - **Isolation.** `--setting-sources project` and `--strict-mcp-config` keep the login, and leave out personal skills, plugins, agents and MCP servers. They are not enough when the project is inside the home folder, as the temporary folder of Windows is: the personal files in `~/.claude/rules/` were still loaded. The kit also passes `--settings` with `claudeMdExcludes` for `~/.claude/CLAUDE.md` and `**/.claude/rules/**`. It gives the project folder as a full path, without short Windows names. A case therefore keeps its own instructions in `CLAUDE.md`, not in `.claude/rules/`.
  - **Environment.** The kit removes the variables that start with `CLAUDE` or `ANTHROPIC`, and sets `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.
  - **Second message.** `--resume <session id>` reaches the same session, and a message can call a skill by its name.
  - **Cost limit.** `--max-budget-usd` counts only the current call, but `total_cost_usd` is the total of the session. For each later message, the kit passes the limit of the session minus that total. If nothing is left, it stops.
- Permissions: a mode that refuses what is not allowed, with a short list: writes inside the temporary project, its check commands, Git reads, a new branch, commits, the version query of `python3`, `python` and `py -3`, and `run_units.py --dry-run` with each of the three. Permission checks are never bypassed, because this runs on the computer of the maintainer.
- It saves the answer, the files that the session read, the changed files and the cost in a folder outside the repository. A fresh reviewer may prepare the comparison with `expected.md`. A person decides: passed, failed, or not valid because of the kit.
- It asks for confirmation before the first paid session, unless `--yes` is given. `--dry-run` prints the commands and starts nothing.

Tests start no session: they check the cases, the prepared project with its history and hashes, that `git status` is empty, and the command.

`SECURITY.md` gets a row for `run.py`. `AGENTS.md` and `docs/README.md` get a row for `trials/`.

## Unit 4: trials and corrections

1. Run one case once. Read its cost and time, and tell the user the expected total before the others start.
2. Run every case once. Then correct the faults together, in the skill or the method page and not in the case, and run `build_skill.py`. A fault of the kit is corrected in the kit.
3. Repeat cases on the final text as [the specification](../specs/plan-run.md#tests) says.
4. Run the cases "script chain" and "State file says done" also in WSL, on the final text.
5. Write in `results.md`: date, system, model, harness version, cases passed, cost, and failures found on the way.

After two failed corrections of the same case, stop and ask.

## Unit 5: publish

The README says how to install and use the skill, and how to update it: "To update, delete the folder of the skill and copy the new one." It also says that no trial ran on macOS. `docs/README.md` no longer says "not built yet". The order is:

1. The trials pass, and the pull request is merged. The status of the specification is "built, waiting for the first real use".
2. The maintainer uses both modes on one real plan, which is the last condition of the specification.
3. A second small pull request sets the status to "done", moves the roadmap to its next step, deletes this plan and removes the links to it.

## How to run this plan

- **Run shape:** `single-session`. The units follow each other, share files and probably fit one context. There is no measure from this project yet.
- **Presence:** attended. Unit 4 needs a decision on cost.
- **Review:** one independent review after unit 3, of the skill text and the trial cases, before the paid trials. One more at the end.
- **Growth limit:** one added unit.
- **Limits of the trials:** the default model of the maintainer, 2 USD at list price for each session and 30 sessions, so at most about 60 USD. A session can pass its budget by a little. At least 13 sessions are needed; the others are for repetitions. At the limit, stop and ask. The real cost is unknown until the first case.
- **Git:** a commit for each unit on `feat-plan-run`, which starts from `master`. The branch is pushed after unit 1, to see CI on macOS, and again after unit 3. CI must pass on all systems before the paid trials. The pull request comes at the end.
