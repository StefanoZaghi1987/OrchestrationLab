# State and recovery

A session can end at any moment: a crash, a usage limit, a closed laptop, a full context. The work survives only if it is on disk. This page says where each fact lives, when to write it, and how to continue after an interruption.

## One home for each fact

Write a fact in one place, and point to it from the others. Copies drift apart, and an old copy can be worse than none: in one test, agents followed an outdated instruction file against the code in 90% of their choices. One sentence that gave the code priority reversed this.

| Fact | Home | Who changes it |
|---|---|---|
| What must be built | Specification | The user approves |
| Units, order, files, checks | Plan | The user approves |
| Choices for this run, limits, scope | [Run brief](../templates/run-brief.md) | The user, or the agent by delegation |
| State of each unit, last verified commit | [State file](../templates/state.md) | One writer: the session that owns the run |
| Decisions and open questions of the run | State file | The same writer |
| What was built, and when | Git commits | Whoever builds the unit |
| Result of a check | Next to the unit in the state file: command, result, commit | The same writer |
| Details of a worker's unit | [Unit report](../templates/unit-report.md) | The worker |
| Lasting rules of the project | Instruction file, such as `AGENTS.md` | The user |
| Personal preferences, for all projects | Personal instruction file of the harness. A run must not depend on it, because it does not reach another person or system | The user |
| Decisions that shape the project | ADR | The user approves |

Three rules follow:

- **The state file says where the run is now.** It is overwritten and stays short. The history is in Git. You do not need a separate log.
- **A task tracker replaces the unit table.** If the project uses one, keep the state of the units there, and leave the table out of the state file. If the tracker has no place for a state or a check result, keep only that missing part in the state file, with the ID of the unit.
- **The conversation and its transcript are not a home.** They may help an investigation, but no fact may exist only there.

## When to write

1. **Before a unit starts:** mark it "in progress", with its starting commit. With workers, add who has it: agent ID, branch and folder. This change of the state file may stay uncommitted until the unit is done or the session stops.
2. **When a decision or a question appears, or an action is refused:** at once, not at the end.
3. **After the check passes:** commit the unit. If the run brief asks for an independent review, the unit stays "in progress" until the review and its repairs are finished. Then run the full check, if the run brief places it here, and mark the unit "done" with the check result and the commit, and commit the state file in a small commit of its own.
4. **Before a pause or a planned stop:** failed attempts, warnings and the exact next step.

Use five states: not started, in progress, blocked, failed, done. "Done" always has a check result. "Blocked" means that the unit waits for an answer or for another unit. "Failed" means that its repair attempts are used up.

```mermaid
stateDiagram-v2
    state "not started" as N
    state "in progress" as P
    [*] --> N
    N --> P: a worker or session starts it
    P --> done: check passed, committed, review finished if asked
    P --> blocked: needs an answer or another unit
    blocked --> P: answer received, or the other unit is done
    P --> failed: repair attempts are used up
    failed --> P: new approach agreed
    done --> P: check, commit or review missing or failed in the debrief
    done --> [*]
```

A worker writes its report to a file **before** it sends its final message. If the message is lost, the work is not.

## Continue after an interruption

```mermaid
flowchart TD
    A["Read plan, run brief, state file,<br/>commits and uncommitted changes"] --> B{"Is a worker<br/>still running?"}
    B -- yes --> C["Wait for it.<br/>Start no second writer"]
    C --> A
    B -- no --> D{"Is a unit<br/>in progress?"}
    D -- no --> H["Next ready unit"]
    D -- yes --> E["Run its check"]
    E -- passes --> F["Review changes, commit,<br/>do the due review, mark done"]
    E -- fails --> G["Continue from the changes,<br/>or set them aside and start again"]
    F --> H
    G --> E
```

1. Read the plan, the run brief and the state file. Then look at the recent commits, the uncommitted changes and the worktrees.
2. Look for workers that are still running. Never start a second writer on the same unit.
3. For each unit "in progress", run its check:
   - it passes: review the changes, commit, do the independent review if it is still due, mark it done;
   - it fails: continue from the changes if they make sense, or set them aside and start the unit again.
4. If the files disagree, trust the code and the checks for what **exists**, and the specification for what **should** exist. Correct the state file, and tell the user.
5. Continue with the next **ready** unit: not done, not blocked, and with all its dependencies done. Follow the dependencies, not a fixed list, because units can be added or blocked during the run.

Every step must be safe to run twice: look first, then act. Steps that are not safe to repeat, such as migrations of real data, deployments and messages, stay with a person.

### What can go wrong

| Signal | What to do | Ask the user? |
|---|---|---|
| The session crashed, or the computer restarted | The steps above | No |
| The usage limit is reached | Wait, or stop with the state on disk. The run brief says which | If the run brief does not say it |
| The context was compacted | Read the run brief and the state file again. Compare them with the last commits; a harness that puts the words back helps, but does not replace reading the files again | No |
| A worker is silent | [Look at three signals](#silent-or-dead), then resume it once, then replace it | No |
| A worker says "done", but no commit or report exists | The unit is not done. Run its check on the files that are there | No |
| A check was stopped before its end | It is "not run", not "passed". Run it again with more time | If it never ends |
| The same check fails after two repairs | Mark the unit "failed", write what was tried | Yes |
| A test that passed before fails now | Stop new units. Find the commit that broke it | If the repair changes the plan |
| The unit is too large | [Split it at a point that can be checked](#a-unit-that-is-too-large) | If its result or an interface changes |
| Files and state file disagree | Trust the code and the checks, correct the state file | Tell the user |
| The user reverses a recorded decision | Find the units that depend on it. Correct a unit that is not done yet. For a finished one, propose a new unit with its own check | The user has just decided |
| The harness was updated during the run | Note the version. Run the last check and a dry run before you go on | If a command or limit changed |

### Silent or dead

Waiting and dead can look the same from outside. If an agent gives no sign for longer than its longest command needs, look at three things: its last note or report, its state in the harness, and new commits or changed files. If one of them moves, wait. If none moves, the silence is a reason to look closer, not a proof. Ask the agent once for its state, and replace it only if no answer comes. First make sure that the old one has stopped: two writers on one unit are worse than a delay.

### Restart, or resume the old conversation?

| Interruption | Better start |
|---|---|
| Between two units | A new session from the files. Nothing of value should be left in the conversation |
| In the middle of a unit | Resume the conversation if you can, **with** the files as they were left. The unfinished reasoning is only there |
| In the middle of a unit, after a wrong path | A new session from the last verified commit, with a note on what failed |

Restoring a conversation without the files is the worst option: the agent believes in changes that do not exist.

## Coordinators in layers

A main session can start a coordinator for each group of units, and that coordinator starts workers. The contexts stay small, but recovery is weaker. Known problems:

- the middle coordinator can end, or stay idle, while its worker goes on;
- the result of a worker may not reach the middle coordinator;
- waiting and dead look the same from outside;
- each layer shortens the report and loses detail.

Prefer two layers. If you need three:

1. The worker commits, and writes its report file, before it answers. The layer above checks files and Git, not only the message.
2. The middle coordinator waits for its worker in the foreground, if the harness allows it.
3. Note the ID of each running agent on disk. A name may be lost after a restart.
4. Try to resume a silent agent once. Then replace it with a fresh one that starts from the files.
5. Give each writer its own worktree. Two agents that share one Git index can commit each other's files.
6. The middle coordinator writes a short report for its group in the folder of the run, and returns only this: units with their state and commits, the result of the full check, decisions to confirm, open questions, minor findings, and the path of the report.
7. A stop message names the last step to finish: "finish the check and the commit of unit 4, then stop". The word "stop" alone is not clear.

A lock with an expiry time is useful only when several writers take units by themselves. With one coordinator, the state file is enough.

## New work during the run

An agent often finds work that the plan does not contain. The list of units is data that the user approved. The agent may propose changes to it, and only some of them without asking.

| New work | What to do |
|---|---|
| Needed by an approved requirement, inside the approved files and interfaces, with its own check | **Add** the unit, write why, continue |
| Useful, but not needed | **Note** it for the debrief, do not build it |
| Changes a requirement, public interface, data format, dependency or security rule | **Stop and ask** |
| Makes finished work invalid | **Stop and ask** |
| Takes the run beyond the growth limit of the run brief | **Stop and ask**: the plan was probably wrong |

### A unit that is too large

If a unit does not fit its context, do not hurry to finish it. Find the last point that a check can prove, commit there, and propose to split the rest into units with their own checks. The agent may do this alone if the parts together give the approved result, and it counts the new units for the growth limit. A change of the result, of an interface or of the order that others depend on needs the user.

### Growth limit

Agree on the growth limit before the start, for example "at most two added units". This rule is a judgement: no good evidence was found on when growth should stop a run.

## Evidence

[State and recovery](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/state-and-recovery.md), [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md), [context boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md). No study compares ways to store the state of a long run in existing code, so the table of homes is a judgement. The table of failures, the three signals and the report of a group are also a judgement. The problems of layers come mostly from open bug reports; how often they happen is unknown.
