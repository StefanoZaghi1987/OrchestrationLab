# The method

This is a method for running an approved implementation plan with AI coding agents. It is based on [research](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/README.md) and has been used on one real job. No trial has compared ways of working yet. The [roadmap](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/roadmap.md) says what comes next.

## Five principles

1. **A unit is finished when a check proves it.** Mistakes left in the code harm every later unit. The word of an agent is not proof.
2. **State lives on disk.** A session can end at any moment. The plan, the code and a short state file must be enough to continue.
3. **Contexts are short and end at a planned point.** The right point is a finished, verified unit.
4. **Start simple.** One writer in one session is the starting point. Each added agent needs a written reason.
5. **People decide what cannot be undone.** Doubts are settled before the run, and decisions made during it are shown after it.

## Four choices

Every run is a combination of four choices. They are independent, so one can change while the others stay.

| Choice | Question | Page |
|---|---|---|
| Context | Where does a context end? | [context.md](context.md) |
| Continuation | Who or what starts the next unit? | [run-shapes.md](run-shapes.md#who-starts-the-next-unit) |
| Verification | Who checks the work, and how deeply? | [verification.md](verification.md) |
| Parallel work | What runs at the same time? | [parallel-work.md](parallel-work.md) |

The first choice gives three [run shapes](run-shapes.md): `single-session`, `session-chain` and `coordinated-workers`. A shape together with the other choices is a [pattern](patterns.md), such as a goal loop or a script chain.

## The course of a run

```mermaid
flowchart LR
    A["Approved plan"] --> B["Preflight<br/>doubts, limits, alternatives"]
    B --> C{"Choice of<br/>run shape"}
    C --> D["Run brief"]
    D --> E["Unit"]
    E --> F{"Check passes?"}
    F -- no --> G["Repair, or stop and ask"]
    G --> E
    F -- yes --> R["Commit<br/>review, if the run brief asks for it"]
    R -- proven errors --> G
    R -- accepted --> H["Update and commit state"]
    H -- more units --> E
    H -- finished or blocked --> I["Debrief<br/>results, decisions, questions"]
    I --> J["Final review by a person"]
```

- **Preflight.** The agent reads the plan and the project, collects doubts, and shows two or three alternatives: [choosing.md](choosing.md). The plan itself may need work first: [plan-readiness.md](plan-readiness.md).
- **Run.** Units are built, checked and recorded one by one.
- **Debrief.** The user gets results with proof, decisions to confirm, open questions and measures: [decisions-and-questions.md](decisions-and-questions.md#the-debrief).

## All pages

| Page | Read it to |
|---|---|
| [choosing.md](choosing.md) | choose how to run a plan |
| [plan-readiness.md](plan-readiness.md) | check that a plan can be run, and review it at a reasonable cost |
| [run-shapes.md](run-shapes.md) | understand the three shapes and what starts the next unit |
| [patterns.md](patterns.md) | see complete ways of working: loops, script chains, layered coordinators, and how to combine them |
| [context.md](context.md) | decide when to continue, compact or restart, and how to hand over by hand or automatically |
| [state-and-recovery.md](state-and-recovery.md) | know where each fact lives, and recover from an interruption |
| [verification.md](verification.md) | decide who checks what, and when to stop |
| [parallel-work.md](parallel-work.md) | decide if several agents may write at once |
| [time-and-tokens.md](time-and-tokens.md) | make a run faster or cheaper without losing quality |
| [unattended-runs.md](unattended-runs.md) | prepare a run without a person watching |
| [several-systems.md](several-systems.md) | use Windows, Linux and WSL for the same project |
| [decisions-and-questions.md](decisions-and-questions.md) | handle choices and doubts before, during and after a run |
| [models.md](models.md) | give roles different models, or use another provider |
| [measuring.md](measuring.md) | measure runs and compare two ways of working |

A [complete example](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/example.md) follows one run through all the steps. Commands and limits of a product are in [docs/harnesses](../harnesses/README.md).
