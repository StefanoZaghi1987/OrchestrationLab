# OrchestrationLab

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![check](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml/badge.svg)](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml)

**Choose how to run an implementation plan with AI coding agents, based on evidence and not on habit.**

You have an approved plan and an AI coding agent such as Claude Code. Should you use one long session, or a clean session for each step? Subagents? Several agents in parallel? A run during the night? Each choice changes the quality of the code, the time and the tokens you spend.

OrchestrationLab helps you, or your agent, to make that choice. It contains:

- **research** on what is known, with sources and limits;
- **a method** in short pages, which does not depend on one product;
- **exact commands** for [Claude Code](docs/harnesses/claude-code.md), the first harness covered in detail;
- **templates** and a small tool that you can use today.

The priorities are always the same: quality first, then time, then tokens.

> **Status: early.** The research and the first version of the method are ready. The method has not been tested in trials yet, and the skill that will apply it does not exist yet. See the [roadmap](docs/roadmap.md).

**Contents:** [Quick start](#quick-start) · [How it works](#how-it-works) · [Three ways to run a plan](#three-ways-to-run-a-plan) · [What the research says](#what-the-research-says) · [Find your way](#find-your-way) · [Questions](#questions)

## Quick start

**With your agent.** Clone this repository next to your project:

```shell
git clone https://github.com/StefanoZaghi1987/OrchestrationLab.git
```

Then open your agent in your project and ask:

```text
Read docs/method/choosing.md in <path to OrchestrationLab>.
Help me choose how to run the plan in <path to the plan>.
Show me two or three alternatives, and wait for my choice.
```

To make this a habit, copy the [rule for the instruction file](templates/agent-rule.md) into your project.

**On your own.** Read [how to choose](docs/method/choosing.md), then copy the [run brief](templates/run-brief.md) and the other [templates](templates/README.md) you need.

**New to agents, context and tokens?** Start with the [concepts](docs/concepts.md), then follow the [complete example](docs/example.md).

## How it works

```mermaid
flowchart LR
    P["Approved<br/>plan"] --> A["Preflight<br/>facts, doubts,<br/>alternatives"]
    A --> B{"You<br/>choose"}
    B --> C["Run<br/>build, check and<br/>record each unit"]
    C --> D["Debrief<br/>proof, decisions,<br/>open questions"]
    D --> E["Your final<br/>review"]
    D -. corrections .-> C
```

1. **Before the run,** the agent reads the plan, asks its questions in one group and shows two or three ways to work. You choose, or you ask the agent to choose and explain.
2. **During the run,** each unit of the plan is finished only when a command proves it. The state is on disk, so a crash or a pause does not lose the work.
3. **After the run,** you get the results with proof, the decisions to confirm and the open questions.

You can stay near the session or leave it alone. Work without you needs [more preparation](docs/method/unattended-runs.md).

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

| Run shape | Start here when | Main risk |
|---|---|---|
| `single-session` | The work fits in one context | A long session is summarised, and rules are lost |
| `session-chain` | The plan is long and its units follow each other | A decision is missing from the files |
| `coordinated-workers` | Decisions between units are frequent, or detailed work must stay out of the main context | Details are lost in short reports |

Independent review, parallel writers and unattended work are options that you can add to each shape. [Read more about run shapes](docs/method/run-shapes.md).

## What the research says

- **Verify each step before you build on it.** In one large study, agents completed 95% of requests given alone, but only 66–84% of requests inside a chain. A request built on broken code failed about twice as often.
- **More agents are not faster by default.** In the largest comparison found, parallel agents made the average run slower in 14 of 15 cases.
- **"Done" needs proof.** In a sample of 435 work reports by agents, 37% had at least one false or unsupported claim.
- **Summaries lose rules.** When a long conversation is compacted, the task usually survives, but many instructions on how to work do not.
- **Nobody has tested the most common case.** No study was found on long, approved plans in a large existing code base.

Sources, limits and disagreements are in the [research notes](docs/research/README.md).

## Find your way

| If you want to… | Read |
|---|---|
| learn the basic ideas | [Concepts](docs/concepts.md) |
| see one run from start to end | [A complete example](docs/example.md) |
| choose how to run a plan | [Choosing](docs/method/choosing.md) |
| see the whole method | [The method](docs/method/README.md) |
| check that a plan is ready | [Plan readiness](docs/method/plan-readiness.md) |
| save time and tokens | [Saving time and tokens](docs/method/time-and-tokens.md) |
| leave a run alone overnight | [Unattended runs](docs/method/unattended-runs.md) |
| know if parallel agents will help | [Parallel work](docs/method/parallel-work.md) |
| use Claude Code features well | [Claude Code](docs/harnesses/claude-code.md) |
| count the tokens and time of past Claude Code sessions | [`measure_runs.py`](docs/harnesses/claude-code.md#measuring) |
| see the evidence | [Research notes](docs/research/README.md) |
| understand a term | [Glossary](GLOSSARY.md) |
| know the aim and limits of the project | [Vision](docs/vision.md) |

The [documentation index](docs/README.md) lists every part and shows how they depend on each other.

## Questions

**Who is it for?** Developers who already use an AI coding agent, write a plan before they code, and want better control over quality, time and cost.

**Do I need Claude Code?** No. The method names no product. Only the exact commands are specific, and [this page](docs/harnesses/README.md) says what to look for in another harness.

**Do I need to install something?** No. The pages and templates are Markdown files. The scripts in `tools/` need Python 3.9 or later and no packages.

**Which way is the best?** None is the best for every job. The usual starting point is one writer, a check after every unit and state on disk.

**Can the agent choose alone?** Yes, if you ask it. Two choices always need your yes: several agents that write at once, and work without you.

**Does it help me write the plan?** Only in part: [plan readiness](docs/method/plan-readiness.md) says what a plan needs and how much review is enough. For a full workflow in Claude Code, from idea to approved plan and final review, see [ClaudeHarness](https://github.com/StefanoZaghi1987/ClaudeHarness).

## Contribute

Corrections, better sources and reports from real use are welcome, failures included. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[Apache-2.0](LICENSE)
