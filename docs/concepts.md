# Concepts

This page explains the ideas behind the project, one at a time. Read it from top to bottom if you are new to AI coding agents. If you only need the meaning of one word, use the [glossary](../GLOSSARY.md).

## 1. Model, harness and agent

A **model** reads text and writes text. It cannot open a file or run a test by itself.

A **harness** is the program around the model, such as Claude Code or Codex CLI. It gives the model tools, runs the commands that the model asks for, and controls what is allowed.

An **agent** is a model that works through a harness to reach a goal. It repeats a simple loop: read, choose an action, look at the result, choose again.

```mermaid
flowchart LR
    U["Your request"] --> M["Model<br/>chooses an action"]
    M --> H["Harness<br/>runs it, if allowed"]
    H --> R["Result<br/>file, test, error"]
    R --> M
    M --> F["Final answer"]
```

**Orchestration** is everything around this loop: how many agents work, what each one knows, who starts the next step, and who checks the result. This project is about orchestration.

## 2. Context and tokens

The model remembers nothing between two requests. The harness sends it everything again each time: instructions, conversation, files that were read, results of commands. This is the **context**. Its size is measured in **tokens**, which are pieces of words. The largest size that a model accepts is its **context window**.

Two things follow:

- **What is not in the context does not exist for the agent.** It cannot follow a rule that it has never read, or that has been removed.
- **A full window is not the only problem.** Quality can fall as the context grows. How much depends on the model and the task ([evidence](research/context-boundary.md)).

## 3. Why a long session costs more

One step of an agent is one request, and each request reads the whole context again. The context also grows with each step.

```mermaid
flowchart LR
    subgraph R1["Request 1"]
        A1["Instructions"]
    end
    subgraph R2["Request 2"]
        A2["Instructions"] --- B2["Step 1"]
    end
    subgraph R3["Request 3"]
        A3["Instructions"] --- B3["Step 1"] --- C3["Step 2"]
    end
    R1 --> R2 --> R3
```

So the cost of a session is not only the text that the agent writes. It is also the same text, read many times.

The **prompt cache** makes this much cheaper. The provider keeps the start of the context for a limited time, and reading it again costs a small part of the normal price. The cache has two limits:

- it expires after a pause, and then the whole context is processed again at full price;
- it works only while the start of the context stays the same. A change of model, for example, loses it.

This is why the number of tokens alone does not tell you the cost. The [research note](research/context-boundary.md) has an example with prices.

## 4. Three ways to continue

When a context is large, there are three options:

- **Continue:** keep everything. Nothing is lost, and each request stays expensive.
- **Compact:** the harness replaces the old conversation with a summary. The task usually survives. Many rules and details do not.
- **Restart:** open an empty context, and let the agent read the files that it needs. Each later request is cheaper, but the new session must first read the project again. Only what is on disk survives.

The best moment for a restart is after a finished and verified piece of work. Passing the work to the new context is a **hand-over**.

Most harnesses can compact automatically. That is a safety net, not a hand-over: the same session goes on with a summary. A hand-over can be automatic too, but it needs an extra part, for example a script that starts a new session for each piece of work. [Context](method/context.md#compaction-and-hand-over-are-different) compares the two and explains the choice.

## 5. State on disk

If the plan, the decisions and the progress exist only in the conversation, a crash or a summary can remove them. If they are in files, any new session can go on from there.

The method uses few files, each with one job:

| File | Answers |
|---|---|
| Plan | What are the steps? |
| Run brief | How did we decide to work this time, and within which limits? |
| State file | Where are we now? What is still open? |
| Git commits | What was built? |

[State and recovery](method/state-and-recovery.md) has the full list.

## 6. Units and checks

A **unit** is one step of the plan, small enough for one context and with its own **check**: a command that shows if it works, such as a test.

An agent can say "done" and be wrong. So the result of the check decides, not the agent. A unit that passed its check on a commit, and its review if one was asked for, is a **verified unit**. It is the unit of progress in this project, and also the unit of cost.

```mermaid
flowchart LR
    A["Build the unit"] --> B{"Check<br/>passes?"}
    B -- no --> C["Repair"] --> B
    B -- "no, after the<br/>last attempt" --> S["Stop and ask"]
    B -- yes --> D["Commit"]
    D --> E["Update the state file"]
    E --> F["Next unit"]
```

The order matters. The next unit is built on this one, and an error that stays in the code makes later work fail too ([evidence](research/verification.md)). Some units also get an independent review between the commit and the state update.

## 7. More than one agent

A **subagent** is an agent started by another agent. It has its own context, so it can read many files and return only a short answer. The main context stays small.

Three roles are common:

- an **explorer** reads and searches, and changes nothing;
- a **worker** builds one unit and then ends;
- a **reviewer** looks at the work of another agent with a fresh context.

An agent that gives units to workers and keeps the plan is a **coordinator**:

```mermaid
sequenceDiagram
    participant U as User
    participant C as Coordinator
    participant W1 as Worker 1
    participant W2 as Worker 2
    participant D as Files and Git
    U->>C: Approved plan and run brief
    C->>W1: Brief for unit 1
    W1->>D: Code, commit, report
    W1-->>C: Short summary
    C->>D: Check result, update state
    C->>W2: Brief for unit 2
    W2->>D: Code, commit, report
    W2-->>C: Short summary
    C->>D: Check result, update state
    C-->>U: Debrief
```

The workers in this picture run **one after the other**. That is a common misunderstanding: several agents do not have to work at the same time. A fresh worker for each unit keeps contexts clean. Parallel work is a separate choice, with its own risks.

More agents also have a price. Each one must read the project from the start, and a short report can lose a detail.

## 8. Parallel work

Agents that only read can often work at the same time without risk for the code. Agents that **write** at the same time can change the same file, or make two changes that merge cleanly and still do not work together.

The gain also has a limit. If each unit needs the one before it, ten agents are not faster than one. In the largest comparison found, parallel agents made the average run slower in most cases ([evidence](research/parallel-work.md)). [Parallel work](method/parallel-work.md) lists the conditions in which it can help.

## 9. Attended and unattended

In an **attended run** you can answer while the agent works. In an **unattended run** nobody can. This changes what must be ready before the start:

- doubts must be settled, because nobody will answer a question;
- permissions must be decided, because a request for approval would stop the work;
- the agent must work inside a real boundary, such as a container or a virtual machine, because nobody will stop a mistake.

An unattended run saves your presence, not your review. See [unattended runs](method/unattended-runs.md).

## 10. The three run shapes

A **run** is the execution of a plan, or of a part of it. A **run shape** puts the ideas above together:

| Run shape | Contexts | What connects them |
|---|---|---|
| `single-session` | One | The conversation |
| `session-chain` | One for each unit or group, in sequence | Files and commits |
| `coordinated-workers` | One for the coordinator, one for each worker | Briefs, reports, files and commits |

A shape does not say who starts the next unit. That is the last idea.

## 11. Loops and patterns

After a unit is verified, something must start the next one: you, a coordinator, a condition or a script. A mechanism that starts the agent again without a message from you is a **loop**. There are two kinds:

- a loop **in the same context**, such as "go on until all tests pass". It is simple, but the context grows;
- a loop **with fresh contexts**, such as a script that opens a new session for each unit. It needs state on disk.

Both need a check that decides if the work is good, and a limit outside the model, so that the loop cannot go on forever.

A run shape, a way to start the next unit and a way to check it make a **pattern**. For example, `session-chain` started by a script is a *script chain*. [Patterns](method/patterns.md) describes the common ones.

No shape or pattern is the best one for every job. The [method](method/README.md) helps you choose, and the [complete example](example.md) shows one choice from the plan to the final report.
