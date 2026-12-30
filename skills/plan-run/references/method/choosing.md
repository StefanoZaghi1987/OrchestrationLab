# Choosing how to run a plan

This page is for a developer or an agent with an approved plan. It ends with a choice written in a [run brief](../templates/run-brief.md), and with a run that is ready to start.

## Who chooses

- **By default, the user.** The agent presents two or three alternatives and recommends one.
- **The agent, when the user delegates the choice** in the request. The agent then writes its choice and reason in the run brief and starts.
- **Always the user,** even after a delegation, for three things: several agents writing at once, work without a person watching, and the start of a script that opens sessions.

## A plan with one or two units

It needs no preflight. Do the work in one session, and run the check of each unit. If a mistake would be serious or hard to undo, add one [independent review](verification.md#when-to-add-an-independent-review). Use the rest of this page only if the user still wants a run.

## The short path for a simple plan

Use it when all of these are true: the plan is [ready](plan-readiness.md), it fits one context, each unit has a check that a command can run, the user stays nearby, and one agent writes.

Collect the facts of step 1, but open a linked page only if a fact is not clear. Skip step 2 and the choice of shape in step 3. Still decide the review of each unit, and the final review, with [the rules](verification.md#when-to-add-an-independent-review). In step 4, recommend `single-session` and show one alternative. Then do steps 5 and 6. During the run, open another page only when you need it, for example [verification](verification.md) before a review.

If one condition is not sure, or stops being true, use the full path.

## 1. Collect the facts

Read what the project can tell you. Ask the user only about facts that would change the choice.

| Fact | Where to look | Why it matters |
|---|---|---|
| Is the plan ready? | [Plan readiness](plan-readiness.md) | A weak plan makes every shape fail |
| Number and size of units, and their dependencies | The plan | Length and possible parallel work |
| Files touched by each unit | The plan and the code | Conflicts |
| Is there a check for each unit? How long does it take on each system of the run? | Tests, build, CI | Without a check, no unattended work |
| Decisions still open | The plan, the user | Questions to settle first |
| Damage a mistake could do | Data, security, public interfaces | Depth of review |
| Will the user be present? For how long? | The user | Attended or unattended |
| On which systems will the run work? | The user, the build | Paths, worktrees and checks: see [several systems](several-systems.md) |
| Limits on time, tokens or quota | The user | Which options are affordable |
| What the harness can do | [Harness pages](../harnesses/README.md) | Some options may be missing |

## 2. Remove what is not possible

- No check that a command can run: **no unattended work**. Write the check first, or stay present.
- No isolation from the computer, credentials and network: **no unattended work**.
- Shared files, unstable interfaces or a weak common test suite: **no parallel writers**.
- An open decision that changes the plan: **do not start** the units that depend on it.
- A harness without a needed function: use the simpler shape.

## 3. Pick the simplest shape that fits

```mermaid
flowchart TD
    P{"Is the plan ready?"} -- no --> Q["Repair the plan<br/>or ask the user"]
    Q --> P
    P -- yes --> X["Remove the options<br/>that are not possible"]
    X --> A{"Does the work fit<br/>in one context?"}
    A -- yes --> S["single-session"]
    A -- no --> B{"Are decisions between<br/>units frequent?"}
    B -- no --> C["session-chain"]
    B -- yes --> D["coordinated-workers<br/>one worker at a time"]
    S --> O["Decide the options:<br/>review, presence,<br/>parallel writers, models"]
    C --> O
    D --> O
    O --> R["Present the alternatives"]
```

A shape still needs somebody or something that starts the next unit. [Patterns](patterns.md) shows the complete combinations, from a goal loop to a script chain.

To see if the work fits in one context, look at the largest context in earlier debriefs of the project. Without a measure, count what the agent must read and change, and treat the answer as uncertain. If you are not sure, `session-chain` is safer: it does not depend on the guess.

Then decide the options:

| Option | Add it when | Page |
|---|---|---|
| Independent review of a unit | A later unit uses its code or data, or a mistake would be serious | [verification.md](verification.md) |
| Final review of the whole change by a fresh agent | Units built in different contexts use each other, or a mistake would be serious | [verification.md](verification.md#when-to-ask-for-a-final-review) |
| Parallel writers | All the conditions on the page hold | [parallel-work.md](parallel-work.md) |
| Unattended work | It [fits the situation](#stay-near-or-leave), and the checklist on the page is complete | [unattended-runs.md](unattended-runs.md) |
| Different models for different roles | There is a measured or clear reason | [models.md](models.md) |

A plan can use more than one shape. For example, build the shared base in one session, then run the independent units as a chain.

### Stay near, or leave

First check that unattended work is [possible](#2-remove-what-is-not-possible). Then compare:

| Situation | Better choice |
|---|---|
| Units are exact, each has a check, and mistakes can be undone | Unattended is a good option |
| You have little time during the run, but time to review after it | Unattended, with fewer units than you can review |
| You expect to change your mind, or the design is still open | Attended |
| It is the first run with this project, tool or setup | Attended. Use it to test the setup |
| Security, real data or a public interface is involved | Attended for those units |
| You do not know the technology well | See below |

**Little knowledge of the technology** is a common reason to leave: your presence would add little. But it also makes the review at the end harder, and that review is what an unattended run depends on. So move the effort to the start. Agree on acceptance checks that you can understand, write down the behaviour that you expect, add an independent review, and ask for a debrief that explains each decision in plain words. If you cannot say how you would notice a wrong result, stay near or make the run smaller.

There is also a middle way: be present for the first unit and for the risky ones, and leave during the others. Plan the stops in the run brief.

### One choice for each milestone

A long project should not have one choice for its whole life. Treat each [milestone](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/GLOSSARY.md) as a run of its own: a new preflight, a new run brief, a new debrief, in a new folder with its own name.

Choose again when:

- a milestone ends;
- the kind of work changes, for example from a shared base to many independent screens;
- the debrief shows many questions, repairs or lost details;
- the user will be more, or less, available than before.

If nothing changed, a quick confirmation is enough: "same shape as the last milestone, for the same reason".

## 4. Present the alternatives

Show two or three real alternatives, the recommended one first. For each one, give:

- the shape and its options, in one sentence;
- expected time, tokens and presence of the user, compared with the simplest alternative;
- the main risk, and what happens if it appears;
- why it is, or is not, the recommendation.

**Be honest about estimates.** Use measures from earlier runs of the same project if they exist. If not, say "no data" and give only the direction, such as "more tokens than one session". The agent's own guess is not a measure, also when it is marked as one. This includes a number that it calculates from its writing speed. Do not calculate a total score: the evidence does not support one.

Example:

> **Recommended: `session-chain`, one session per unit, you nearby.** Seven units follow each other and each has a test. Time: about the same as one long session. Tokens: probably lower after the third unit; no data for this project. Main risk: a hand-over that misses a decision, so each session ends with the state file.
>
> **Alternative: `coordinated-workers`.** You keep one conversation. More tokens. Better if you expect to change your mind between units.
>
> **Not advised: parallel writers.** Units 3 to 6 change the same two files.

## 5. Write the run brief

Fill in the [template](../templates/run-brief.md): shape, options, limits, checks, scope, permissions and stop rules. State exactly what the agents may change. A clear scope is one of the cheapest protections against unwanted actions.

## 6. Prepare and start

```mermaid
flowchart LR
    A["Run the check:<br/>it passes now"] --> B["Branch<br/>for the run"]
    B --> C["Run brief<br/>and state file"]
    C --> D["Commit the plan<br/>and both files"]
    D --> E["Start<br/>the first unit"]
```

1. Run the checks that exist already. An error that is there before the run would look like an error of the first unit.
2. Create a branch for the run. If there are other uncommitted changes, decide first what to do with them.
3. Put the run brief and the first [state file](../templates/state.md) in one folder of the project, for example `docs/runs/<name>/`. Use a new name for each run, also for a new run of the same plan. In the state file, every unit is "not started".
4. Commit the plan and both files. Everyone who can read the repository can read them.
5. Start in the way that you chose:

| The next unit is started by | Start |
|---|---|
| You | "Read the plan, the run brief and the state file. Build the next ready unit, run its check, commit, update the state file, then stop." |
| A coordinator | The same files, and: "Give each unit to a fresh worker, one at a time, with a filled copy of the unit brief. Check each result before the next one." Before the start, put an empty [unit brief](../templates/unit-brief.md) and [unit report](../templates/unit-report.md) in the folder of the run |
| A script | The command on the page of your [harness](../harnesses/README.md). Begin with its dry run |

Write the words or the command in the line "Start" of the run brief, before the commit. To continue after a pause, use them again. The state file says where the run is.

### Limits for a script

| Limit | Value |
|---|---|
| Units | The units that are left, or the groups that are left if each session builds a group |
| Time | The longest unit in earlier debriefs, times the units that are left, times 1.5. Without a measure, ask the user for the longest time |
| Turns and cost of each session | The defaults of the script, unless a debrief shows that a unit needed more |

A limit that is too low stops a session in the middle of a unit. The factor 1.5 is a judgement.

If the project has no test yet, or if no check can pass before the first unit, build the first unit in an attended session. Start the script after it. An empty check that passes proves nothing.

## Evidence

[Modern methods](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/modern-methods.md), [parallel work](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/parallel-work.md), [unattended runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/unattended-runs.md). The order of the questions is a judgement. It follows the principle "start simple". The advice on presence, on milestones and on the short path is also a judgement.
