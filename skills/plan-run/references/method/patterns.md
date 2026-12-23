# Patterns

A [run shape](run-shapes.md) says how contexts are organised. A **pattern** is a complete way of working: a run shape, plus who starts the next unit, plus who checks the result. This page describes the patterns worth knowing, how they combine, and when each one fits.

You do not have to choose from this list. It shows what usually goes together, and what each combination costs.

## The patterns in one table

| Pattern | Run shape | The next unit is started by | Fits | Main risk |
|---|---|---|---|---|
| [Steered session](#steered-session) | `single-session` | You | Small work, open design | The session grows and is compacted |
| [Goal loop](#goal-loop) | `single-session` | A goal condition | One clear result that a command can prove | It stops too early, or never |
| [Clean start for each unit](#clean-start-for-each-unit) | `session-chain` | You | A long plan, with you nearby | A decision is missing from the files |
| [Script chain](#script-chain) | `session-chain` | A script | Many exact units in sequence, also without you | The script cannot judge a bad plan |
| [One coordinator](#one-coordinator) | `coordinated-workers` | The coordinator | Frequent decisions between units | The coordinator fills up |
| [Layered coordinators](#layered-coordinators) | `coordinated-workers` | A coordinator for each group | A plan too long for one coordinator | Hard to repair after an interruption |
| [Script with short coordinators](#script-with-short-coordinators) | Both | A script starts each group, a coordinator each unit | Long, unattended work with decisions inside each group | Most parts to prepare |
| [Scripted fan-out](#scripted-fan-out) | `coordinated-workers`, parallel | A workflow script | Many similar, independent units | No answer from you during the run |

## The patterns side by side

The direction of time and tokens is compared with a steered session for the same plan. It is a judgement, not a measure, and there is no total score.

| Pattern | Context of the part that goes on | After a crash | Your questions and changes during the run | Set-up | Time | Tokens |
|---|---|---|---|---|---|---|
| Steered session | Grows with all the work | Resume, or restart from the files | At any moment | None | Baseline | Baseline. They rise as the session grows |
| Goal loop | Grows with all the work | Set the condition again | You can write, but the loop aims at its condition | One sentence | Less waiting for you | As a steered session, plus the judge |
| Clean start for each unit | New for each unit | Start the unit again from the files | Between two units | State file | Your short message for each unit | Often lower on a long plan |
| Script chain | None: a script | Start the script again | Only after a stop | State file, exact checks, limits | No waiting between units | Often lower on a long plan |
| One coordinator | Grows slowly, with reports | A new coordinator from the files | At any moment, in one place | State file, briefs | Similar: one worker at a time | Higher: each worker reads the project |
| Layered coordinators | Grows very slowly | Hardest: a layer can be lost | At any moment, at the top | Briefs and reports on every layer | Similar | Higher than one coordinator on a short plan. Unknown on a long one |
| Script with short coordinators | None: a script | Start the script again | Only after a stop | As a script chain, plus groups | No waiting between groups | Higher than a script chain |
| Scripted fan-out | None: a script | Depends on the harness | Usually none | A workflow, isolation for each writer | Shorter, if the units are independent | Highest |

Three comparisons decide most cases:

- **Goal loop or script chain?** Both go on without you. The loop keeps one growing context, and a model judges the end. The chain starts clean, and a command judges the end. For more than a few units, prefer the chain.
- **One coordinator or script chain?** The coordinator can answer, change the order and talk to you. The script cannot, but it does not fill up or forget. Frequent decisions ask for the coordinator, exact units for the script.
- **Layered coordinators or script with short coordinators?** Both keep every context short. The first keeps a conversation at the top. The second is easier to start again.

## Which one?

```mermaid
flowchart TD
    A{"Does the work fit<br/>in one context?"} -- yes --> B{"Can one command<br/>prove the result?"}
    B -- "yes, and you want<br/>to look away" --> GL["Goal loop"]
    B -- "no, or you want to steer" --> ST["Steered session"]
    A -- no --> C{"Frequent decisions<br/>between units?"}
    C -- no --> D{"Will you start<br/>each unit?"}
    D -- yes --> CS["Clean start<br/>for each unit"]
    D -- no --> SC["Script chain"]
    C -- yes --> E{"Does one coordinator<br/>have room for all units?"}
    E -- yes --> OC["One coordinator"]
    E -- no --> N{"Is a new coordinator after<br/>some verified units enough?"}
    N -- yes --> OC
    N -- no --> F{"Will you be there<br/>to repair it?"}
    F -- yes --> LC["Layered coordinators"]
    F -- no --> SS["Script with<br/>short coordinators"]
```

Follow the arrows after the steps in [choosing](choosing.md), not instead of them. Scripted fan-out is not in the picture, because it needs all [the conditions for parallel writers](parallel-work.md#conditions-for-parallel-writers).

## What a loop is

Much advice on agents speaks of *loops*. A loop is any mechanism that starts the agent again without a new message from you. Three questions describe every loop:

1. **What starts the next turn?** A condition, a clock, a message from a worker, or a script.
2. **Does the context stay or start fresh?** A goal condition and a timer continue the same conversation. A script can start a new one each time.
3. **What ends it?** This must include a limit outside the model: attempts, units, money or time.

```mermaid
flowchart LR
    subgraph G["Loop in the same context"]
        G1["Turn"] --> G2{"Condition<br/>true?"}
        G2 -- no --> G1
    end
    subgraph S["Loop with fresh contexts"]
        S1["New session,<br/>one unit"] --> S2{"Check passes,<br/>units left?"}
        S2 -- yes --> S1
    end
```

The first kind is simple, but the context grows with each turn. The second needs state on disk, and each unit starts clean. A loop of either kind repeats mistakes as well as work, so it is only as good as its check.

## The patterns

### Steered session

You and one agent work in one conversation. Read-only helpers may search for it. This is the starting point for small work and for plans that are not exact yet.

**Move on when** the session has been compacted, or when most of your messages are only "continue".

### Goal loop

You write a condition, such as "all tests in `tests/api` pass and the linter reports nothing". After each turn, a model judges if it is true, and the agent goes on until it is.

- **The judge may see only the conversation.** Ask the agent to show the output of the check.
- **Name the other good endings too:** a question that blocks the work, a number of turns, a result that is impossible. Without them, "continue until done" fights against "stop and ask".
- **A number of turns in the condition is not a hard limit,** because a model judges it. If you leave, add a limit that the harness or a script enforces.
- **It does not clean the context.** For several units, a fresh context for each one is the better loop.

### Clean start for each unit

After each verified unit you close the conversation and start a new one, which reads the files. The hand-over is [a pointer, not a story](context.md#a-good-hand-over). It costs you one short message for each unit, and you see every result.

### Script chain

The same chain, but a script starts each session. It is the simplest form of [automatic hand-over](context.md#automatic-hand-over): the context ends because the process ends.

```mermaid
flowchart TD
    S["Script"] --> A["New session:<br/>build the next ready unit"]
    A --> B{"New commit, nothing uncommitted,<br/>check passes?"}
    B -- no --> X["Stop and report"]
    B -- yes --> Q{"What is left?"}
    Q -- "only units that wait<br/>for an answer" --> W["Stop and show<br/>the question"]
    Q -- "ready units,<br/>inside the limits" --> A
    Q -- nothing --> D["Debrief"]
```

- **The script holds the control, the session holds the judgement.** The script knows only commits, exit codes and limits.
- **It can carry out a wrong plan very well.** So the plan must be [ready](plan-readiness.md), and the first run attended.
- **It answers no question.** An open question stops its unit. The other ready units continue.

OrchestrationLab has a small script of this kind, and of the kind [with short coordinators](#script-with-short-coordinators), for [Claude Code](../harnesses/claude-code.md#a-chain-of-sessions-with-run_unitspy).

### One coordinator

A session holds the plan and gives each unit to a fresh worker, one at a time. You talk to one agent only, and it stays free of details. See the [diagram](run-shapes.md#coordinated-workers).

- **Send every investigation to a worker,** also the ones that start from your own question. Otherwise the coordinator slowly becomes a normal long session.
- **When it fills up, replace it.** At a verified unit, a new coordinator can start from the same files.

### Layered coordinators

This is also called *nested orchestration*. The main session starts a coordinator for each group of units, and each coordinator starts its own workers.

```mermaid
flowchart TD
    M["Main session<br/>plan, decisions, you"] --> C1["Coordinator<br/>units 1 to 4"]
    M --> C2["Coordinator<br/>units 5 to 8"]
    C1 --> W1["Worker 1"]
    C1 --> W2["Worker 2 ..."]
    C2 --> W5["Worker 5"]
    C2 --> W6["Worker 6 ..."]
```

- **It gives** small contexts on every level, and a main session that you can still talk to.
- **It costs** one more layer that shortens reports and can fail. A middle coordinator can end while its worker goes on, and nobody outside the session can rebuild the tree.
- **Hand over at the top only,** between two groups: see [which level hands over](context.md#which-level-hands-over).
- **Before you use it,** read [coordinators in layers](state-and-recovery.md#coordinators-in-layers), and check how many layers your harness allows.

### Script with short coordinators

A script starts one session for each group of units. Inside, that session is a coordinator with fresh workers, and it ends with its group.

```mermaid
flowchart TD
    S["Script<br/>order, limits, checks"] --> K1["Session: coordinator<br/>units 1 to 4"]
    S --> K2["Session: coordinator<br/>units 5 to 8"]
    K1 --> A1["Workers, one at a time"]
    K2 --> A2["Workers, one at a time"]
    K1 --> F["Files and Git"]
    F --> K2
```

It joins the strong side of two patterns. The top layer is a script, so it does not fill up or forget, and it can be started again. Judgement stays in short contexts. Compared with layered coordinators, you lose the live conversation at the top.

It is plausible for long unattended work, but **not proved**: the comparison is one of the [hypotheses](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/roadmap.md#hypotheses-to-test). Start with a simple script chain, and add the coordinator only if units inside a group need decisions. The choice can differ between milestones: exact units as a script chain, and a coordinator only for the groups that need judgement.

### Scripted fan-out

A script gives many similar units to many workers at once, for example the same change in fifty files. The results come back to the script, not to a context. It is fast only if the units are truly independent, and usually you cannot answer questions during the run.

## Not a pattern for building

- **A timer** that wakes the agent is for waiting: a CI result, a review, a deployment. Units do not become ready at fixed times.
- **A cloud or background session** is a place where a pattern runs. It changes what must be prepared, not who decides.
- **A team of equal agents** that share a task list suits open research. An approved plan already has its order.

## How to combine them

Combine by giving each part the job that it does best:

| Job | Best done by |
|---|---|
| Order, limits, checks, restart | A script |
| Decisions inside a unit or a group | An agent with a short context |
| Memory | Files and Git |
| Decisions that cannot be undone, and the final review | You |

### A goal condition on a coordinator

This is a common wish: a coordinator gives units to fresh workers, and a goal condition keeps it going until the milestone is finished. The parts work together, but they do different jobs:

| Part | What it gives | What it does not give |
|---|---|---|
| Workers | Detailed work stays out of the main context | A reason to go on |
| Report of a worker | It starts the next turn of the coordinator | Proof that the unit works |
| Goal condition | A guard against stopping too early, if [the hypothesis](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/roadmap.md#hypotheses-to-test) is right | A clean context, or a check of the facts |

```mermaid
flowchart TD
    C["Coordinator:<br/>next ready unit"] --> W["Fresh worker:<br/>build, check, commit"]
    W --> R["Report arrives,<br/>coordinator checks files and Git"]
    R --> J{"Goal condition<br/>true?"}
    J -- "no, a unit is ready" --> C
    J -- "yes: all units done, only questions<br/>left, or the limit is reached" --> E["Debrief"]
```

- **Use it for one milestone,** with you nearby, when a coordinator tends to stop before the list is finished. If it does not, the report of each worker is already enough to go on.
- **Do not judge an idle coordinator.** Some harnesses hold the judge back while a worker runs. If yours does not, each empty turn reads the whole context for nothing.
- **It does not replace a hand-over.** The coordinator still fills up. When you replace it, set the condition again: it may disappear with the conversation.
- **For work without you, prefer a script** as the part that goes on. It reads facts, and the judge of a condition may read only the conversation.

### Layered coordinators with a builder and a reviewer for each unit

This is another common wish: a light main session gives groups of units to a coordinator. Under it, each unit has a fresh worker and a fresh reviewer. Units that do not touch the same files are built at the same time, in separate worktrees.

```mermaid
flowchart TD
    M["Main session<br/>plan, decisions, you"] --> C["Coordinator<br/>of one group"]
    C --> W["Fresh worker<br/>builds one unit"]
    W --> K{"Check<br/>passes?"}
    K -- no --> W
    K -- yes --> Q{"Review asked for<br/>by the run brief?"}
    Q -- yes --> R["Fresh reviewer,<br/>changes nothing"]
    R -- "proven errors" --> W
    R -- accepted --> S["Coordinator updates<br/>the state file"]
    Q -- no --> S
    S -- "next unit" --> C
    S -- "group finished" --> M
```

It joins [layered coordinators](#layered-coordinators), [independent review](verification.md#when-to-add-an-independent-review) and [parallel writers](parallel-work.md). Judge each part alone:

| Part | Judgement |
|---|---|
| Light main session, one coordinator for each group | Good when one coordinator has no room for the whole plan, and you are there. For a shorter plan, [one coordinator](#one-coordinator) does the same with one layer less to repair |
| Fresh worker for each unit | Good. This is the default of every coordinated run |
| Fresh reviewer for each unit | Good for units with risk. For **every** unit, it adds a context and a wait each time, also where a script check and the final review are enough. Let the run brief name the units |
| Worktrees when units do not share files | Not enough as a rule. Separate files do not prevent a [semantic conflict](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/GLOSSARY.md), and the gain may be small. [All the conditions](parallel-work.md#conditions-for-parallel-writers) must hold, and you must agree |

How to run it well:

- **Start with one worker at a time.** Add parallel workers for one group, after a group in sequence has gone well.
- **The coordinator starts the reviewer,** not the worker. An author does not choose its own judge.
- **With worktrees, the coordinator is the integrator.** It merges one unit at a time, and runs the common tests after each merge. It does not repair a conflict itself: a fresh worker does.
- **Groups follow each other.** Two coordinators at the same time multiply the conflicts and the reviews that wait for you.
- **Follow [the rules for layers](state-and-recovery.md#coordinators-in-layers),** because this is the pattern that is hardest to recover.

**When it fits:** a long plan, you nearby, frequent decisions inside the groups, and several units with real risk. **When it does not:** exact units in sequence, where a [script chain](#script-chain) needs fewer agents, or a night without you, where a [script with short coordinators](#script-with-short-coordinators) is easier to start again.

Three rules keep a combination healthy:

1. **One part starts the next unit.** A goal condition inside a coordinator that is started by a script gives three opinions on what "finished" means.
2. **Add one part at a time,** for a reason that you can write down.
3. **Change the pattern between milestones,** not in the middle of one. A plan can build its shared base in a steered session and continue as a script chain.

## Evidence

[Modern methods](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/modern-methods.md), [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md), [state and recovery](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/state-and-recovery.md), [mechanisms of Claude Code](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md). The parts are documented and some are studied. No study compares the complete patterns on long, approved plans, so the tables, the decision diagram, the two worked combinations and the three rules are a judgement.
