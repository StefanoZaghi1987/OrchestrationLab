---
name: plan-run
description: Prepares and closes the run of an approved implementation plan. Use it when the user asks how to run a plan with several units, wants to prepare, start or continue a run, or asks for a debrief of a run. It does not build units.
---

# Plan run

All paths to `references/` and `scripts/` start from the folder of this file. The pages call it `<path to this skill>`. Open a reference only when a step names it. If it names a section, find the heading, and read only that section. Run one simple command in each call: loops and chains are often refused.

## Choose the mode

An **open run** has a run brief, and its state file does not say that the user closed it. State files are in `docs/runs/*/`, or where the project says. Each run has its own branch, so look in all of them, local and remote:

```shell
git log --branches --remotes --author-date-order --format=%h --name-status -- ":(top,glob)docs/runs/**/state.md"
```

The first commit that names a state file has its newest copy, and only this copy decides: `git show <commit>:<file>`. If it shows `D` there, or `R` with this file as the old name, the file is gone, and the run is not open. Uncommitted changes in the current folder are newer still. Remote branches show only the last fetch.

| The user gives | Do this |
|---|---|
| The path of a plan | Preflight for this plan. If it has an open run, follow P5 |
| The word `debrief` | Debrief of the open run. If several are open, ask which one. If none, say so |
| Neither, and no run is open | Find a plan, ask the user to confirm it, then do the preflight |
| Neither, and several runs are open | Show them and ask |
| Neither, and one run is open | If a unit is not done, follow P9. If every unit is done, do the debrief |

If the open run is on another branch, name it, and ask before you change to it or make a local branch. If `git worktree list` shows the branch in another folder, the user continues there.

- **P5. Never overwrite an open run.** If this plan has one, offer to continue it. If another plan has one in the same folder, name it, and ask the user to finish it first or to use a separate worktree.
- **P9. To continue an open run,** show its state and its open questions first, and then how to continue. When the user says so, follow the run brief with its line "Start" (if it is missing, step 6 of `references/method/choosing.md`), and the section "Continue after an interruption" of `references/method/state-and-recovery.md`.

## Preflight

### 1. Read

Read the plan, the instruction files of the project and the Git status. Find the check commands. The first change comes in step 8.

**If the plan has one or two units,** say that it needs no preflight, name the check of each unit, propose to do the work in one session, and stop here. If a mistake would be serious or hard to undo, also propose one review by a fresh agent. Go on only if the user insists.

Then read `references/method/choosing.md`: it explains steps 3 to 8.

- **P7. Helpers** may search the project. They only read.

### 2. Check the plan

Compare the plan with the section "What a ready plan contains" of `references/method/plan-readiness.md`. Report only gaps that would block a unit or make its check impossible. Each gap becomes a question in step 5, and the answer goes into the run brief. If an answer cannot or did not close it, stop here: name the gap, and ask the user to correct the plan first. You never change it.

### 3. Collect facts

Fill the table of facts in `choosing.md`. Mark each fact as read, told by the user, or unknown. In `references/method/verification.md`, decide the review of each unit with the section "When to add an independent review", and the final review with the section "When to ask for a final review".

Then test the conditions of the short path in `choosing.md`. **If all are true, take it:** skip step 4, and in step 6 show `single-session` and one alternative, from `choosing.md` alone.

### 4. Remove what is not possible

Say which options are not possible, and why. Read only what the case needs:

- **What the harness can do:** its page in `references/harnesses/` is long. List its headings, then read only the section on this subject. If this harness has no page, use the section "If your harness has no page" of `references/harnesses/README.md`.
- **The user asks for speed or fewer tokens:** `references/method/time-and-tokens.md`.
- **The user asks for parallel work:** `references/method/parallel-work.md`.
- **The user names models or a short quota:** `references/method/models.md`.
- **The user will not be present:** `references/method/unattended-runs.md`.
- **P3. Unattended work** needs a check command for every unit and an isolation boundary, such as the container of `scripts/run_isolated.py`. If one is missing, name the unit or the boundary, and refuse. If the user accepts the risk, refuse again, and write no run brief, command or steps for it. Offer an attended run, or say what must change first. Name every other open item of the checklist in `unattended-runs.md`: the run cannot start before it is closed.

### 5. Ask

Ask the open questions in one group. For each one, give the context in one or two sentences, two to four options with their effect, and your recommendation first. State an obvious default instead of asking.

### 6. Present the alternatives

Show two or three, the recommended one first, or one if only one is possible. Each one is a pattern: run shape, who starts the next unit, who checks. Compare them with the section "The patterns in one table" of `references/method/patterns.md`. Read the section of a pattern only before you recommend it. For each, give time, tokens, presence of the user, form of hand-over and main risk.

- **P1. Estimates** come from earlier debriefs or measures of the same project. Without them, write "no data" and give only the direction. Your own guess is not a measure, also when you mark it as one or calculate it.
- **P8. A script** is offered only if the page of this harness describes it. Name its limits. If the project has no test yet, or no check can pass before the first unit, that unit is built in an attended session, and the dry run and the script come after it.

### 7. Let the user choose

Wait for the choice. If the user delegated it in the request, choose and write the reason.

- **P2. An explicit yes** of the user is needed for parallel writers, for unattended work and for the start of a script that opens sessions, also after a delegation. A dry run needs no yes.

### 8. Record

1. Run the checks that exist already. If one fails, show it: the run starts only after the user decides.
2. Ask everything that is still open in one message. If the project is on its main branch, propose a branch for the run. If other changes are not committed, name them and ask what to do with them. Before the first run, say that everyone who can read the repository can read the files of the run. Ask once for the branch and the commit together, or not at all after a delegation.
3. Prepare the line "Start" from step 6 of `choosing.md`.
4. Fill `references/templates/run-brief.md` and `references/templates/state.md`. Put both in `docs/runs/<name>/`, unless the project has another rule, with a name that no earlier run has. The start commit is the last commit before these files. Every unit is "not started". The session that builds does not load this skill, so the run brief holds all that it needs. **If workers build the units,** also copy `references/templates/unit-brief.md` and `references/templates/unit-report.md`, empty, into the same folder.
5. Commit only the plan, the files of the run, and the task tracker files changed for this run. If the user refuses, leave the files uncommitted, and say that a script cannot start.
6. Show both paths and the exact way to start.

**If a script starts the units,** "Start" is the complete command: Python, the path of the script, the check, and the limits from "Limits for a script" in `choosing.md`. The script is `scripts/run_units.py`, or `scripts/run_isolated.py` for unattended work. Its section in the harness page and its `--help` are enough to use it. They have the options for groups of units and for a task tracker: add them if they fit the choice. The path is relative to the root of the project. If the skill is outside it, show the full path to the user, but write `<path to plan-run>` in the line "Start". Ask `python3` for its version, then `python`, then `py -3`. Use the first one that is 3.9 or later, and ask again on another system. After the commit, do the dry run: it also proves the check.

- **P4. Stop after the record.** After a delegation, you can start the run, within P2, unless the user asked only to prepare it. Otherwise, wait for the user.
- **P6. An execution skill** that will be used is named in the run brief, with the rule that wins where the two differ. Only the state file, with the task tracker if there is one, records the units. A progress file of that skill is a working note.

## Debrief

If the run brief or the state file is missing, say so, and continue with Git and the plan.

### 1. Collect

Read the state file, the task tracker if the state file names one, the unit reports, the log of a script (`run_units/<name>.log` in the folder that `git rev-parse --git-common-dir` names), the commits since the start commit, and the uncommitted changes. Measure tokens and time for the period of the run with the tool in the section "Measuring" of the harness page.

- **D3. Measures** come from a tool or from the user. Include the longest unit and the largest context: the next preflight needs them. Say which sessions the numbers include. Write "no data" for an unknown value.

### 2. Prove

Run the full check if the run brief names one, then the check of each unit marked "done". A full check that passes also proves the unit checks that it contains. For each unit, look for the commit, the recorded result, and the review if the run brief asks for one. Compare the existing tests with the start commit.

**Final review.** If the run brief asks for one, every unit is proved, and the state file shows none, or the code changed after it, start one fresh agent that changes nothing. Give it the plan, the full check, and the difference from the start commit, or from the last final review. A merge that only joins commits is no change. Ask only for errors that it can prove, each with one simple command that shows it. Run that command yourself, also if it was refused to the agent. Each error becomes a question in step 4: recommend a new unit. No agent possible? Write "not done".

- **D1. "Not proved"** is the state of a unit without a check result, a commit or a review that the run brief asks for, or whose check fails now, whatever the state file says. If a merge joined the commits of the run in one, the merge commit takes their place: say so. While there are uncommitted changes outside the folder of the run and the files of the task tracker, list them and prove no unit.
- **D2. Always list** changes to existing tests, checks that did not run and refused actions. Write "none" only if a record shows it. Without a record, write "no record".

### 3. Report

Fill `references/templates/debrief.md` and write it as `debrief.md` in the folder of the run. It replaces an earlier one.

### 4. Ask

Show the decisions to confirm and the open questions, with options and your recommendation first. Ask for the minutes that the user spent, if nobody recorded them.

- **D4. Repair no code.** Correct the state file, and name the repair as the next step, after the debrief. Do not ask if you may repair now. If the user agrees, record it, commit as in step 5, and stop: the repair starts at a later request.

### 5. Record

1. Write the answers in the state file, and the final review with its commit and result. Write the minutes in the debrief, marked "from memory" if nobody noted them.
2. Set a unit back to "in progress" if its own check, commit or review is missing or fails, but not only for uncommitted changes.
3. If the full check or the check of the script fails now, say so first. The next step is a repair in an attended session, before a new unit, a new start or the end of the run.
4. Turn each correction into a proposed unit with its own check. Add it as "not started" if the user accepts it.
5. Ask if the run is closed, and record the answer.
6. After one yes of the user, commit only the debrief, the state file, the unit reports, and the task tracker files changed for this run.

- **D5. Do not approve the work.** End with the next step and who does it.
