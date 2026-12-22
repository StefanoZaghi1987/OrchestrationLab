---
name: plan-run
description: Prepares and closes the run of an approved implementation plan. Use it when the user has a plan with several units and asks how to run it, wants to prepare, start or continue a run, or asks for a debrief of a run. The preflight checks the plan, compares ways of working and records the choice. The debrief proves each unit and lists decisions and open questions. It does not build units.
---

# Plan run

This skill has two modes:

- **Preflight,** before the run: prepare the choice, and record it.
- **Debrief,** after the run or at a planned stop: show the results so that a person can check and correct them.

It does not build units. After the preflight, the run follows the run brief.

All paths to `references/` and `scripts/` start from the folder of this file. The pages call it `<path to this skill>`. Read a reference only when a step names it or a fact is not clear.

## Choose the mode

An **open run** has a run brief, and its state file does not say that the user closed it. Look in `docs/runs/*/`, or where the instructions of the project say.

| The user gives | Do this |
|---|---|
| The path of a plan | Preflight for this plan. If the plan has an open run, follow P5 |
| The word `debrief` | Debrief of the open run. If there are several, ask which one. If there is none, say so |
| Neither | Look for open runs, then follow the list below |

- **No open run:** look for a plan, ask the user to confirm it, then do the preflight.
- **Several:** show them and ask which one.
- **One, and a unit is not done:** follow P9.
- **One, and every unit is done:** do the debrief.

## Preflight

### 1. Read

Read the plan, the instruction files of the project, the state file if there is one, and the Git status. Find the check commands. Then read `references/method/choosing.md`: it explains steps 3 to 8. Change nothing before step 8.

### 2. Check the plan

Compare the plan with `references/method/plan-readiness.md`. Report only gaps that would block a unit or make its check impossible. Each gap becomes a question in step 5, and the answer goes into the run brief. If an answer cannot close the gap, or did not close it, stop here: name the gap, and ask the user to correct the plan first. Do not correct it yourself.

### 3. Collect facts

Fill the table of facts in `choosing.md`. Mark each fact as read, told by the user, or unknown. Look for measures in the debriefs of earlier runs.

Then test the conditions of the short path in `choosing.md`. **If all are true, take it:** skip step 4, and in step 6 show `single-session` and one alternative, from `choosing.md` alone. Decide the review of each unit with `references/method/verification.md`. Do not open `patterns.md`, `run-shapes.md`, `parallel-work.md` or `unattended-runs.md`.

### 4. Remove what is not possible

Remove the options that are not possible, and say why. For what the harness can do, read its page in `references/harnesses/`. If the user asks for speed or for parallel work, read `references/method/parallel-work.md`. If the user will not be present, read `references/method/unattended-runs.md`.

### 5. Ask

Ask the open questions in one group. For each one, give the context in one or two sentences, two to four options with their effect, and your recommendation first. Do not ask what the project can tell you. State an obvious default instead of asking.

### 6. Present the alternatives

Show two or three, the recommended one first. Show one if only one is possible. Each one is a pattern from `references/method/patterns.md`: run shape, who starts the next unit, who checks. For each, give time, tokens, presence of the user, form of hand-over and main risk. No measure from this project? Write "no data".

### 7. Let the user choose

Wait for the choice. If the user delegated it in the request, choose and write the reason. P2 still applies.

### 8. Record

1. Fill `references/templates/run-brief.md` and `references/templates/state.md`. Put both in `docs/runs/<name>/` of the project, unless the project has another rule. The start commit is the last commit before these files. Every unit is "not started".
2. Before the first run of the project, say that everyone who can read the repository can read these files.
3. If the project is on its main branch, propose a branch for the run. Ask once for the branch and the commit together. Commit only the plan, these two files, and the files of the task tracker that you changed for this run. If the user delegated the choice, do it without asking.
4. If the user refuses, leave the files uncommitted, and say that a script cannot start.
5. If other changes are not committed, name them and ask what to do with them. Do not add them to your commit.
6. Run the checks that exist already. If one fails, show it. The run does not start before the user decides.
7. Show both paths and the exact way to start, from step 6 of `choosing.md`.

**If a script starts the units,** give the complete command. Try `python3`, `python` and `py -3`, and use the first one that runs Python 3.9 or later on this system. Write the path of the script inside this skill, relative to the root of the project, the check of the project, and limits for units and time that fit the plan. On another system, try the Python commands again. Run the dry run first, after the commit.

### Rules of the preflight

- **P1. Estimates** come from earlier debriefs or measures of the same project. Without them, write "no data" and give only the direction, such as "more tokens than one session". Never invent a number. Your own guess is not a measure, also when you mark it as one. This includes a time that you calculate from your writing speed, whoever gave you that speed.
- **P2. An explicit yes** of the user is needed for parallel writers, for unattended work and for the start of a script that opens sessions, also after a delegation. A dry run needs no yes.
- **P3. Unattended work** is not offered if a unit has no check command, or if there is no isolation boundary. Name the unit or the missing boundary. This has no exception: if the user accepts the risk or promises to look at the result later, refuse again. Write no run brief, no command and no steps for an unattended run on this basis. Offer an attended run, or say what must change first. If another item of the checklist in `unattended-runs.md` is open, name it: the run cannot start before it is closed.
- **P4. Stop after the record.** The preflight ends with the run brief and the state file. If the user delegated the choice, you can then start the run, within P2, unless the user asked only to prepare it. If not, wait for the word of the user.
- **P5. Never overwrite an open run.** If this plan has one, offer to continue it. If another plan has one in the same folder, name it, and ask the user to finish it first or to use a separate worktree.
- **P6. An execution skill** that will be used is named in the run brief, with the rule that wins where the two differ, for example on review depth. The state file, together with the task tracker if the project uses one, stays the only record of the units. A progress file of that skill is only a working note.
- **P7. Helpers** may search the project if they only read. Do not start writers.
- **P8. A script** is offered only if the page of this harness describes it. Name its limits, and recommend its dry run first.
- **P9. To continue an open run,** show its state and its open questions first, and then how to continue. Go on as in P4: continue when the user says so, and follow the run brief. Overwrite nothing.

## Debrief

The input is the run brief and the state file. If one is missing, say so, and continue with Git and the plan.

### 1. Collect

Read the state file, the task tracker if the state file names one, the unit reports, and the log of the script if there is one: the page of the harness says where it is. Read the commits since the start commit in the run brief, and the uncommitted changes.

### 2. Prove

Run the check of each unit marked "done" again, and the full check if the run brief names one. For each unit, look for the commit and the recorded result, and for the review if the run brief asks for one. Compare the existing tests with the start commit.

### 3. Report

Fill `references/templates/debrief.md` and write it as `debrief.md` in the folder of the run. It replaces an earlier debrief of the same run, which stays in Git.

### 4. Ask

Show the decisions to confirm and the open questions, with options and your recommendation first. If the minutes that the user spent are not recorded, ask for them.

### 5. Record

1. Write the answers in the state file. Write the minutes in the debrief, marked "from memory" if nobody noted them.
2. Set a unit back to "in progress" if its own check, commit or review is missing or fails. Uncommitted changes alone are not a reason.
3. If the full check or the check of the script fails now, say so first. The next step is a repair in an attended session, before a new unit, a new start of the script or the end of the run.
4. Turn each correction into a proposed unit with its own check. Add it as "not started" if the user accepts it.
5. Ask if the run is closed, and record the answer. Only the user closes a run.
6. Commit only the debrief, the state file, and the files of the task tracker that you changed for this run, after one yes of the user.

### Rules of the debrief

- **D1. "Not proved"** is the state of a unit without a check result, without a commit, without a review that the run brief asks for, or whose check fails now, whatever the state file says. While there are uncommitted changes outside the folder of the run and the files of the task tracker, list them and prove no unit.
- **D2. Always list** changes to existing tests, checks that did not run and refused actions. Write "none" only if a record shows it. If nobody recorded it, write "no record".
- **D3. Measures** come from a tool or from the user. Write "no data" for an unknown value, never an estimate of your own.
- **D4. Repair no code.** Correct the state file, and propose the rest. Do not ask if you may repair now. Name the repair as the next step, after the debrief. If the user agrees with it, record the answer, commit as in step 5, and stop: the repair starts when the user asks for it after that.
- **D5. Do not approve the work.** End with the next step and who does it.
