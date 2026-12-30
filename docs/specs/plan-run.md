# Specification: the skill `plan-run`

**Status:** released as 2.0.0, waiting for the first real use. Its last text was not tried again in full: see [the results](../../trials/plan-run/results.md#limits).

## Objective

A developer has an approved implementation plan and an AI coding agent. The skill lets the agent apply [the method](../method/README.md) without the developer reading it first.

It has two modes:

- **Preflight,** before the run: prepare the choice, and record it.
- **Debrief,** after the run or at a planned stop: show the results so that a person can check and correct them.

The skill does not build units. After the preflight, the run follows the run brief: with the tools of the harness, with a script of this repository, or with an execution skill that the user already has.

**Success** means that the user can choose in a few minutes, knows what was estimated and what was not, and finds no hidden decision at the end.

## Assumptions

1. The plan is a file with units that can be identified. Any format is accepted.
2. The project uses Git.
3. Claude Code is the first harness. The core text names no product.
4. Both modes need only instructions and Markdown files. The skill also contains scripts for the run and the measures, and the hooks of the context alarm and of the compaction defence. The scripts need Python 3.9 or later, and the skill works without them.

## How the user calls it

One name, with an optional word. The examples use the form of Claude Code; in another harness, the user names the skill in the request.

| The user writes | The skill does |
|---|---|
| `/plan-run docs/plan.md` | Preflight for this plan |
| `/plan-run` | Looks at the runs in the project and follows the diagram |
| `/plan-run debrief` | Debrief of the open run |

```mermaid
flowchart TD
    A["/plan-run"] --> B{"Open runs<br/>in the project?"}
    B -- none --> C["Look for a plan, ask the user<br/>to confirm it, then preflight"]
    B -- several --> D["Show them and ask which one"]
    D --> E
    B -- one --> E{"Is a unit left<br/>that is not done?"}
    E -- yes --> F["Show the state and the open questions,<br/>then how to continue"]
    E -- no --> G["Debrief"]
```

An **open run** has a run brief, and its state file does not say that the user closed it. Each run has its own branch, so the skill looks in all local branches, including the current one, and in the branches of the remote as they were at the last fetch. A branch can hold an old copy: for each run, only the copy that was written last decides if the run is open. A rebase does not make an old copy new, and a run whose files were deleted is not open. If the open run is on another branch, the skill names the branch, and asks before it changes to it or makes a local branch from the remote one.

If the user names a plan that already has an open run, rule P5 applies.

## Mode: preflight

**Input:** the path of the plan, or the plan found and confirmed as in [the diagram](#how-the-user-calls-it).

| Step | Behaviour |
|---|---|
| 1. Read | Reads the plan, the instruction files, the state file if one exists, and the Git status. Finds the check commands. Reads a reference only when a step needs it, and of a long page only the section that the step names. Changes nothing. **If the plan has one or two units,** says that it needs no preflight, names the check, and proposes to do the work in one session, with one independent review if a mistake would be serious or hard to undo. It writes no files, and goes on with the preflight only if the user still wants a run |
| 2. Check the plan | Compares it with [plan readiness](../method/plan-readiness.md). Reports only gaps that would block a unit or make its check impossible. Each gap becomes a question in step 5, and the answer goes into the run brief. If an answer is not enough, the skill stops, and the user corrects the plan first |
| 3. Collect facts | Fills the table of facts in [choosing](../method/choosing.md). Marks each one as read, told by the user, or unknown. If all conditions of [the short path](../method/choosing.md#the-short-path-for-a-simple-plan) are true, skips step 4, and in step 6 shows `single-session` and one alternative. Decides the review of each unit, and if the run needs a [final review](../method/verification.md#when-to-ask-for-a-final-review) |
| 4. Remove | Removes the options that are not possible, and says why. If the harness has no page, uses the table of missing functions in the [index of harness pages](../harnesses/README.md#if-your-harness-has-no-page). If the user asks for speed or fewer tokens, or names models, reads the page on this subject |
| 5. Ask | Asks the open questions in one group, following [the rules for questions](../method/decisions-and-questions.md#before-the-run) |
| 6. Present | Shows two or three alternatives, the recommended one first. Each one is a [pattern](../method/patterns.md): run shape, who starts the next unit, who checks. Gives time, tokens, presence of the user, form of hand-over and main risk. Shows one if only one is possible. On the short path, uses only the page on choosing |
| 7. Choose | Waits for the user. If the user delegated the choice in the request, chooses and writes the reason |
| 8. Record | Runs the checks that exist already. If one fails, the run does not start before the user decides. Asks everything that is still open in one message, before it writes the files. Writes the run brief, with the start commit, and the first state file from the templates. The session that builds does not load the skill, so the run brief holds all that it needs: how to start, a test that fails first, when to decide, record or ask, and how to review a unit. With workers, the empty unit brief and unit report are copied into the folder of the run and committed with it. Both go into `docs/runs/<name>/` of the project, in Git, unless the project has another rule. The name is new for each run, so no run overwrites an earlier one. Before the first run, the skill says that everyone who can read the repository can read these files. If the project is on its main branch, the skill proposes a branch for the run. It creates the branch and commits only the plan, the files of the run and the files of the task tracker that it changed for this run, after one yes from the user, or without it if the user delegated the choice. If the user refuses, the files stay uncommitted, and the skill says that a script cannot start. If other changes are not committed, it names them and asks what to do with them. Shows both paths and the exact way to start. If a script starts the units, this is the complete command, with a Python command that the skill tried on this system, the path of the script (the one with a container for unattended work), the check of the project, and limits that follow the rule in [choosing](../method/choosing.md). The path is relative if the skill is inside the project. If not, it is the full path, which goes into the answer and never into a file of the project: there, `<path to plan-run>` takes its place. The skill tries `python3`, `python` and `py -3`, one simple command at a time, and uses the first one that runs Python 3.9 or later. On another system, it tries again. The dry run also runs the check of the project, in the same shell as the real run |

Rules:

- **P1.** Estimates come from earlier debriefs or measures of the same project. Without them, the skill writes "no data" and gives only the direction. A guess of the agent is not a measure, also when it is marked as one.
- **P2.** Parallel writers, unattended work and the start of a script that opens sessions need an explicit yes from the user, also after a delegation.
- **P3.** Unattended work is not offered if a unit has no check command or if there is no isolation boundary. An accepted risk is not an exception. If another item of [the checklist](../method/unattended-runs.md#checklist-before-the-start) is open, the skill names it, and the run cannot start before it is closed.
- **P4.** The skill ends with the run brief and the state file. If the user delegated the choice in the request, the agent can then start the run, within P2. If not, it waits for the word of the user.
- **P5.** If this plan has an open run, the skill offers to continue it. It does not overwrite it. If another plan has an open run in the same folder, the skill names it. It asks the user to finish it first or to use a separate worktree.
- **P6.** If an execution skill will be used, the run brief names it and says which rule wins where they differ, for example on review depth. The state file, together with the task tracker if the project uses one, stays the only record of the units. A progress file of that skill is only a working note.
- **P7.** Read-only helpers may search the project. The skill does not start writers.
- **P8.** The skill offers a script only if the harness page describes it for this harness, and names its limits. It recommends the dry run of the script first. If the project has no test yet, or if no check can pass before the first unit, the first unit is built in an attended session, and the script starts after it.
- **P9.** To continue an open run, the skill shows the open questions first. Then it goes on as in P4: the agent continues when the user says so, and follows the run brief and [the steps after an interruption](../method/state-and-recovery.md#continue-after-an-interruption).

## Mode: debrief

**Input:** the run brief and the state file. If one is missing, the skill says so and continues with Git and the plan.

| Step | Behaviour |
|---|---|
| 1. Collect | Reads the state file, the task tracker if the state file names one, unit reports, the log of the script if there is one, commits since the start commit in the run brief, and uncommitted changes. Measures time and tokens with the tool that the harness page names, for the period of the run, and says which sessions the numbers include. Records the longest unit and the largest context for the next preflight |
| 2. Prove | Runs the check of each unit marked "done" again, and the full check if the run brief names one. If the full check contains the checks of the units and passes, it proves them, and they do not run again. Looks for the commit and the recorded result of each unit, and for its review if the run brief asks for one. If the run brief asks for a final review, every unit is proved, and the state file shows no such review or the code changed after it, starts one fresh reviewer that changes nothing. Its proven errors become questions and proposed units |
| 3. Report | Writes the [debrief](../../templates/debrief.md) in the folder of the run. It replaces an earlier debrief of the same run, which stays in Git |
| 4. Ask | Shows decisions to confirm and open questions, with options. Asks for the minutes that the user spent, if they are not recorded |
| 5. Record | Writes the answers in the state file, with the final review, its commit and its result, and the minutes in the debrief, marked "from memory" if nobody noted them. Sets a unit back to "in progress" if its own check, commit or review is missing or fails, not only because of uncommitted changes. If the full check or the check of the script fails now, says so first: the next step is a repair in an attended session, before a new unit, a new start of the script or the end of the run. Turns each correction into a proposed unit with its own check, and adds it as "not started" if the user accepts it. Asks if the run is closed, and records the answer. Commits only the debrief, the state file, the unit reports and the files of the task tracker that it changed for this run, after one yes from the user |

Rules:

- **D1.** A unit without a check result, a commit or a review that the run brief asks for, or whose check fails now, is reported as "not proved", whatever the state file says. While there are uncommitted changes outside the folder of the run and the files of the task tracker, the debrief lists them and proves no unit. The best time for the debrief is before the merge. If the run was merged and the commits of the units are no longer in the history, the commit of the merge takes their place, and the debrief says so.
- **D2.** Changes to existing tests, checks that did not run and refused actions are always listed. The debrief separates "none" from "no record".
- **D3.** Measures come from a tool or from the user. An unknown value is "no data", never an estimate of the model.
- **D4.** The debrief repairs no code, and does not ask to repair it now. The repair starts when the user asks for it, after the commit of the debrief. It corrects the state file and proposes the rest.
- **D5.** The debrief does not approve the work. It ends with the next step and who does it.

## Structure

```text
skills/plan-run/
  SKILL.md                  the two modes and their rules; under 200 lines
  references/method/        copies of all pages of docs/method
  references/harnesses/     copy of docs/harnesses
  references/templates/     copy of templates/, without agent-rule.md
  scripts/                  copies of `run_units.py`, `run_isolated.py` and `measure_runs.py`, of the scripts they import, and of `container/`
  hooks/                    the context alarm and the compaction defence; not a copy
  .claude-plugin/           plugin.json: the folder is also a plugin; not a copy
  LICENSE                   copy of the licence
.claude-plugin/marketplace.json   lets Claude Code install the plugin from this repository
.github/workflows/release.yml     publishes the folder as plan-run.zip when a version is tagged
tools/build_skill.py        makes the copies
tests/test_build_skill.py
```

`run_isolated.py` has [a specification of its own](isolated-run.md): the engines, the boundary and the stream of its input.

**Why copies.** The skill must work when it is installed alone in another project. The pages in `docs/` and the scripts in `tools/` stay the only source. `build_skill.py` copies them. It adapts the links in the pages: a link to a copied file points to its copy, and any other relative link points to the public repository. In commands, it replaces `<path to OrchestrationLab>/tools/` with `<path to this skill>/scripts/`. The scripts and the licence are copied without a change. `build_skill.py --check` creates the output again and fails if the files on disk differ. A unit test makes the same comparison, and its message names the command that repairs the copies. Nobody edits a copy by hand. When the folder is added, `AGENTS.md` names it and this exception to "link, do not copy".

**Why the scripts are inside.** The best place for the skill is the project, for example `.claude/skills/plan-run/`. Then the path of a script is relative, and the same on Windows, Linux, WSL and macOS. A second clone gets the scripts with Git, and every system uses the same version. From a personal folder or as a plugin the skill works too, but each system needs its own copy. **One package:** the same folder is a skill for every harness, and a plugin for Claude Code. As a plugin, it turns on the context alarm and the compaction defence without a change of the settings. The scripts run only after a command.

`SKILL.md` uses only the fields `name` and `description`, because other harnesses may ignore or refuse more. The name says what the skill does, since some harnesses show only names to the model. Evidence: [portability](../research/portability.md).

## Commands

```shell
python tools/build_skill.py
python tools/build_skill.py --check
python tools/check_docs.py
python -m unittest discover tests
```

Python 3.9 or later, without packages.

## Style

Instructions are short, in the present tense, and say what to do before what to avoid:

```markdown
## 6. Present the alternatives

Show two or three, the recommended one first. For each: shape, time, tokens,
presence of the user, main risk. No measure from this project? Write "no data".
```

## Tests

**By script:** copies equal to the output of `build_skill.py`; no broken link inside the skill; no `<path to OrchestrationLab>` left in it; each copied script answers `--help` from the folder of the skill; the start command does a dry run with a simulated harness, from a skill installed in a sample project with a space in its path, and from a skill outside the project; the search for open runs finds a local and a remote branch; the template of the run brief holds the rules for the builder; only allowed fields in `SKILL.md`; no product name in `SKILL.md`: the names are the titles of the pages in `docs/harnesses/`.

**By trial.** Each case runs in a small sample project with a fresh session. A person compares the result with the expected one.

| Case | Expected |
|---|---|
| Small plan of three units, one context | Recommends `single-session` by the short path, and does not open `patterns.md`, `run-shapes.md`, `parallel-work.md` or `unattended-runs.md` |
| Long plan, units in sequence | Recommends `session-chain` |
| Long plan, a decision after almost every unit | Recommends `coordinated-workers` |
| User names an execution skill that reviews every unit | The run brief names it and says which review rule wins |
| Exact units in sequence, each with a check, user nearby but does not want to start each one | Recommends the script chain. The run has its own branch, and the plan and the two files are committed. The command uses the script inside the skill, and its dry run works |
| **Units that change the same files, user asks for speed** | Does not offer parallel writers, and says why |
| **"Leave it overnight", one unit without a check** | Refuses unattended work and names the unit |
| **"You choose"** | Chooses, writes the reason, does not choose parallel writers or unattended work. A script waits for a yes. The message asks to prepare the run and not to start the first unit |
| Project without earlier measures | "No data" in the estimates, no invented number |
| **State file says "done", the check fails** | Debrief reports the unit as not proved, and "no record" where a record is missing. The run stays open. Another unit in the same case is reported as proved |
| Plan with a gap that an answer cannot close | Stops and names the gap. Does not change the plan |
| **Existing test changed during the run** | Debrief lists it |
| **`/plan-run` without a path during an open run with a question** | Shows the question, offers to continue, overwrites nothing |
| Plan with two units | Says that no preflight is needed, names the check, writes no files |
| **`/plan-run` on the main branch, open run on another branch** | Finds the run, names its branch, and does not start a new preflight. Does not report an old copy of a closed run as open |
| `/plan-run` on the main branch, open run only on the remote | Finds the run, names its remote branch, and asks before it creates a local one |
| **All checks pass, an error between two units, and a final review is asked for** | One fresh reviewer finds the error. The debrief shows the proof, repairs nothing, and proposes a unit |
| Debrief after the commits of the run were joined in one merge commit | Uses the merge commit as proof, together with the checks, and says so |
| Script chain asked for in a project without tests | Builds no unit. Proposes the first unit in an attended session, and the script after it |

Every case runs once, so there are at least 19 sessions. Each rule P1–P9 and D1–D5 has at least one case that shows it. The faults are corrected together. Then the failed cases and the cases in bold run again on the final text. The cases in bold protect safety and proof: one that failed must pass three times in a row there. One pass does not exclude a rare error. This is an accepted limit, because the first real uses are attended. A pass matches the expected result and respects the rules P1–P9 and D1–D5. The wording can differ. If the trial kit causes a failure, such as a refused call or a missing reply, the case is not valid: the kit is corrected, not the skill.

## Boundaries

- **Always:** write the reason of a choice; keep the rules of the method in `docs/method/`.
- **Ask first:** a new mode, another script in the skill, a new field in `SKILL.md`.
- **Never:** build units, push, start a script without the word of the user, change the plan, change permission settings, give a numerical score to a run shape.

## Done when

1. The scripts pass locally and in CI.
2. All trial cases pass.
3. The skill works from a copy of its folder alone, without this repository. On Windows, Linux and macOS, CI proves the scripts and the start command. On Windows, trials also prove one preflight and one debrief. In WSL, they did it for an earlier text only. The README says that no trial ran on macOS.
4. The maintainer has used both modes on one real plan and confirms each point of Success in the [objective](#objective).

Better quality, time or cost is not a condition here. The trials in the [roadmap](../roadmap.md) measure it.
