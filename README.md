# OrchestrationLab

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![check](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml/badge.svg)](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml)

**Choose how to run an implementation plan with AI coding agents, based on evidence and not on habit.**

You have an approved plan and an AI coding agent. Should you use one long session, or a clean session for each step? Subagents? Several agents in parallel? A run during the night? Each choice changes the quality of the code, the time and the tokens you spend.

OrchestrationLab collects the evidence, turns it into a small modular method, and gives you files that you can use today. The method is general. The first harness covered in detail is [Claude Code](docs/harnesses/claude-code.md).

> **Status: early.** The research and the first version of the method are ready. The method has not been tested in trials yet, and the skill that will apply it does not exist yet. See the [roadmap](docs/roadmap.md).

## What the research says

- **Verify each step before you build on it.** In one large study, agents completed 95% of requests given alone, but only 66–84% of requests inside a chain. A request built on broken code failed about twice as often.
- **More agents are not faster by default.** In the largest comparison found, parallel agents made the average run slower in 14 of 15 cases.
- **"Done" needs proof.** In a sample of 435 work reports by agents, 37% had at least one false or unsupported claim.
- **Summaries lose rules.** When a long conversation is compacted, the task usually survives, but many instructions on how to work do not.
- **Nobody has tested the most common case.** No study was found on long, approved plans in a large existing code base.

Sources, limits and disagreements are in the [research notes](docs/research/README.md).

## Three ways to run a plan

```mermaid
flowchart LR
    subgraph A["single-session"]
        A1["One context<br/>does all units"]
    end
    subgraph B["session-chain"]
        B1["Session 1<br/>unit 1"] --> B2["Session 2<br/>unit 2"] --> B3["Session 3<br/>unit 3"]
    end
    subgraph C["coordinated-workers"]
        C0["Coordinator"] --> C1["Worker<br/>unit 1"]
        C0 --> C2["Worker<br/>unit 2"]
    end
```

| Run shape | Start here when |
|---|---|
| `single-session` | The work fits in one context |
| `session-chain` | The plan is long and its units follow each other |
| `coordinated-workers` | Decisions between units are frequent, or detailed work must stay out of the main context |

Independent review, parallel writers and unattended work are options that you can add to each shape. [Read more about run shapes](docs/method/run-shapes.md).

## Use it today

**With your agent.** Clone this repository next to your project, and ask:

```text
Read docs/method/choosing.md in <path to OrchestrationLab>.
Help me choose how to run the plan in <path to the plan>.
Show me two or three alternatives, and wait for my choice.
```

**On your own.** Read [how to choose](docs/method/choosing.md), then copy the [run brief](templates/run-brief.md) and the other [templates](templates/README.md) you need.

## Find your way

| If you want to… | Read |
|---|---|
| choose how to run a plan | [Choosing](docs/method/choosing.md) |
| see the whole method | [The method](docs/method/README.md) |
| check that a plan is ready | [Plan readiness](docs/method/plan-readiness.md) |
| leave a run alone overnight | [Unattended runs](docs/method/unattended-runs.md) |
| know if parallel agents will help | [Parallel work](docs/method/parallel-work.md) |
| spend fewer tokens | [Context](docs/method/context.md) and [Measuring](docs/method/measuring.md) |
| use Claude Code features well | [Claude Code](docs/harnesses/claude-code.md) |
| see the evidence | [Research notes](docs/research/README.md) |
| understand a term | [Glossary](GLOSSARY.md) |
| know the aim and limits of the project | [Vision](docs/vision.md) |

## Who it is for

Developers who already use an AI coding agent, write a plan before they code, and want better control over quality, time and cost. You do not need a specific workflow. If you want one for Claude Code, [ClaudeHarness](https://github.com/StefanoZaghi1987/ClaudeHarness) covers the steps from idea to approved plan and final review.

## Contribute

Corrections, better sources and reports from real use are welcome, failures included. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[Apache-2.0](LICENSE)
