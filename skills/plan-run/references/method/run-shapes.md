# Run shapes

A run shape says how contexts and roles are organised during a run. Three shapes cover the methods found in the [research](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/modern-methods.md). Parallel writing, independent review and unattended work are options that can be added to each shape.

| Shape | In one line | Start here when |
|---|---|---|
| `single-session` | One context does the whole job | The work fits in one context |
| `session-chain` | One clean context per unit or group of units, one after the other | The plan is long and its units follow each other |
| `coordinated-workers` | A light coordinator gives each unit to a fresh worker | Decisions between units are frequent, or detailed work must stay out of the main context |

## `single-session`

One agent carries out the plan, runs the checks and commits after each unit. Read-only helpers may search the code for it.

```mermaid
flowchart LR
    subgraph S["One context"]
        U1["Unit 1<br/>check, commit"] --> U2["Unit 2<br/>check, commit"] --> U3["Unit 3<br/>check, commit"]
    end
```

- **Good for:** a small plan, tightly connected changes, or a user who wants to steer.
- **Cost:** each request reads the whole context again. Cost grows as the session grows.
- **Main risk:** a long session is compacted, and rules that exist only in the conversation are lost.
- **Leave it when:** the work no longer fits in one context, or progress stops.

## `session-chain`

Each unit starts in a clean context. The new session reads the plan, the run brief, the state file and the recent commits, runs the check again, and builds the next unit.

```mermaid
sequenceDiagram
    participant S1 as Session 1
    participant D as Files and Git
    participant S2 as Session 2
    S1->>D: Unit 1: code, commit, state file
    Note over S1: The context ends
    S2->>D: Reads plan, run brief, state, commits
    S2->>S2: Runs the last check again
    S2->>D: Unit 2: code, commit, state file
    Note over S2: The context ends
```

- **Good for:** long plans with units in sequence, and unattended work.
- **Cost:** each start must read the project again. Notes on disk make this much cheaper.
- **Main risk:** a poor hand-over. What is not in the files does not reach the next session.
- **Needs:** a reliable check for every unit, and state on disk.

Fresh sessions recover quickly, but studies rarely show a better final result than one long session. The gain is in cost, control and recovery. Do not expect better code from a restart alone.

## `coordinated-workers`

A coordinator holds the plan and the decisions. A fresh worker builds each unit and returns a short report. The coordinator does not write code, and it does not read full diffs or logs.

```mermaid
sequenceDiagram
    participant U as User
    participant C as Coordinator
    participant W as Worker for one unit
    participant D as Files and Git
    loop For each unit
        C->>W: Unit brief
        W->>D: Code, commit, unit report
        W-->>C: Summary
        C->>D: Checks the result, updates the state
        opt A decision is needed
            C->>U: Question with options
            U-->>C: Answer
        end
    end
```

- **Good for:** units that need a decision between them, and long plans where the user wants one place to talk to.
- **Cost:** a context for each worker, plus the coordinator. Studies often find two to four times the cost of one agent when subagents are used freely.
- **Main risk:** details lost in short reports, and a coordinator that slowly fills up. A task started by a user message, such as an investigation, should also go to a worker.
- **Default:** one worker at a time. This keeps contexts clean and avoids merge conflicts.

For a very long plan, each group of units can have its own coordinator: see [layered coordinators](patterns.md#layered-coordinators).

## Who starts the next unit

| Starter | Fits | Watch out for |
|---|---|---|
| A person | The next step needs judgement | Waiting time |
| The coordinator | Few connected units, user nearby | It may declare the work finished too early |
| The completion notice of a worker | The same, with no cost while waiting | An interrupted worker may send no useful report |
| A goal condition judged by a model | One clear result that a command can prove | The judge may read only the conversation |
| A timer | Waiting for something outside, such as CI | It is the wrong rhythm for building units |
| An outer script | Many units in sequence, with nobody present | It cannot judge. It needs exact checks and stop rules |
| A scripted workflow | Many similar, independent units | Little or no input from the user during the run |

Whatever starts the next unit, **a command decides that the last one is finished**. Set the limits outside the model: a maximum number of attempts, a budget and a time.

A shape and a starter together make a [pattern](patterns.md). That page shows the common ones, for example a goal loop, a script chain or layered coordinators, and how to combine them.

## Combinations to avoid

- Several writers on the same files.
- A loop without a reliable automatic check.
- A coordinator that also writes code, reviews it and declares it finished.
- Peer agents that share a task list without a coordinator, for a plan that is already approved.

## Changing shape during a run

Change only at a verified unit. Update the state file, write the reason in the run brief, and tell the user. If the user chose the shape, ask first.

## Evidence

[Modern methods](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/modern-methods.md), [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md), [context boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md). No study was found on long, approved plans in existing code, so the choice between shapes is partly a judgement.
