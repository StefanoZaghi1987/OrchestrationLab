# OrchestrationLab

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![check](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml/badge.svg)](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml)

**Choose how to run an implementation plan with AI coding agents, based on evidence and not on habit.**

You have an approved plan and an AI coding agent such as Claude Code. Should you use one long session, or a clean session for each step? Subagents? Several agents in parallel? A run during the night? Each choice changes the quality of the code, the time and the tokens you spend.

OrchestrationLab helps you, or your agent, to make that choice. It contains:

- **research** on what is known, with sources and limits;
- **a method** in short pages, which does not depend on one product;
- **exact commands** for [Claude Code](docs/harnesses/claude-code.md), the first harness covered in detail;
- **a skill**, [`plan-run`](#install-the-skill), that applies the method in your project with one command;
- **templates** and [three small tools](#tools) that you can use today, on Windows, Linux and WSL.

The priorities are always the same: quality first, then time, then tokens.

> **Status: early.** You can use the skill, the method, the templates and the tools today, with you nearby. The method and the templates were used on one real job. The skill and the tools were tried only on small examples.

**Contents:** [Today and next](#what-works-today-and-what-comes-next) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Three ways to run a plan](#three-ways-to-run-a-plan) · [Patterns](#patterns-loops-scripts-and-coordinators) · [Hand-over](#when-the-context-is-full) · [Tools](#tools) · [What the research says](#what-the-research-says) · [Find your way](#find-your-way) · [Questions](#questions)

## What works today, and what comes next

| You want to… | Today | Next |
|---|---|---|
| choose how to run a plan | One command, [`/plan-run`](#install-the-skill). Without the skill, your agent reads [one page](docs/method/choosing.md) | The first use of the skill on a real plan |
| build the units one after the other, without starting each one | [`run_units.py`](#tools), with you nearby. The skill contains it | More real jobs |
| know when a session is too long | [`context_alarm.py`](#tools) | A trial in a long session |
| get a report that you can check | `/plan-run debrief`, which runs the checks again, or the [debrief template](templates/debrief.md) | The first use of the skill on a real plan |
| leave a run alone at night | [A checklist](docs/method/unattended-runs.md). You must supply the isolated environment | A tested environment, after the first real jobs |
| know that all this saves time and tokens | No proof yet, only [evidence from others](docs/research/README.md) | More real jobs, with measures |

The [roadmap](docs/roadmap.md) has the order and the open questions.

## Quick start

Clone this repository next to your project:

```shell
git clone https://github.com/StefanoZaghi1987/OrchestrationLab.git
```

Then choose one of three ways.

### Install the skill

Copy the folder `skills/plan-run` into the folder for skills of your project. In Claude Code, this is `.claude/skills/`. In your project, on Linux, WSL, macOS or Git Bash:

```shell
mkdir -p .claude/skills
cp -r "<path to OrchestrationLab>/skills/plan-run" .claude/skills/
```

In PowerShell:

```powershell
New-Item -ItemType Directory -Force .claude/skills
Copy-Item -Recurse "<path to OrchestrationLab>/skills/plan-run" .claude/skills/
```

Commit the folder, so that every clone of the project has it. Then start a new session in the project:

| You write | You get |
|---|---|
| `/plan-run docs/plan.md` | **Before the run:** a check of the plan, the open questions, two or three ways to work, and a record of your choice |
| `/plan-run` | The state of an open run and how to continue it, or a search for a plan |
| `/plan-run debrief` | **After the run:** each check again, what is proved and what is not, and the decisions for you |

The skill does not build the units and does not push. It works without this repository.

**To update,** delete the folder of the skill and copy the new one.

**What was tried:** [13 small cases](trials/plan-run/results.md) in Claude Code, on Windows, and two of them also in WSL. No trial ran on macOS: there, only the automatic tests of the scripts run. The skill was not used on a real plan yet.

### Ask your agent, without the skill

Open your agent in your project and ask:

```text
Read docs/method/choosing.md in <path to OrchestrationLab>.
Help me choose how to run the plan in <path to the plan>.
Show me two or three alternatives, and wait for my choice.
```

After your choice, the agent writes the run brief and the state file, and you [start the run](docs/method/choosing.md#6-prepare-and-start).

To make this a habit, copy the [rule for the instruction file](templates/agent-rule.md) into your project.

### On your own

Read [how to choose](docs/method/choosing.md), then copy the [run brief](templates/run-brief.md) and the other [templates](templates/README.md) you need.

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

## Patterns: loops, scripts and coordinators

A run shape becomes a complete way of working when you add who starts the next unit:

| Pattern | In one line |
|---|---|
| Steered session | You and one agent, in one conversation |
| Goal loop | The agent goes on until a condition is true |
| Clean start for each unit | You open a new session after each verified unit |
| Script chain | A script starts one session for each unit, and checks the result |
| One coordinator | An agent gives each unit to a fresh worker |
| Layered coordinators | A coordinator for each group of units, under a main session |
| Script with short coordinators | A script for order and limits, short coordinators for decisions |
| Scripted fan-out | Many similar, independent units at once |

[Patterns](docs/method/patterns.md) explains each one with a diagram, helps you choose, and shows how to combine them.

## When the context is full

Automatic **compaction** and automatic **hand-over** are not the same. Compaction puts a summary in the place of the conversation, and rules can get lost. A hand-over ends the session and starts a new one from the files.

```mermaid
flowchart LR
    A["Unit verified,<br/>state on disk"] --> B{"Who starts the<br/>next session?"}
    B -- you --> C["Manual hand-over"]
    B -- "you, after a warning<br/>on the size" --> D["Hand-over with an alarm"]
    B -- a script --> E["Automatic hand-over,<br/>one session per unit"]
```

[Context](docs/method/context.md#automatic-hand-over) explains the choice, and the [Claude Code page](docs/harnesses/claude-code.md#hand-over) has the setup.

## Tools

Python scripts for Claude Code, without packages. They do not push, and they do not change your settings. The sessions that `run_units.py` starts are told not to push, but only a permission rule or branch protection prevents it. On Linux and WSL, write `python3` if `python` is missing.

| Tool | Use it to | Start |
|---|---|---|
| [`run_units.py`](docs/harnesses/claude-code.md#a-chain-of-sessions-with-run_unitspy) | build the units of a plan one after the other, each in a new session, with a check after each and a log | In your project: `python <path to OrchestrationLab>/tools/run_units.py docs/runs/NAME --check "COMMAND"` |
| [`context_alarm.py`](docs/harnesses/claude-code.md#the-context-alarm) | tell Claude to finish its unit and save the state when the context becomes large | Status line and hook |
| [`measure_runs.py`](docs/harnesses/claude-code.md#measuring) | count tokens and time of past sessions | `python <path to OrchestrationLab>/tools/measure_runs.py ~/.claude/projects/FOLDER`, with [the folder of your project](docs/harnesses/claude-code.md#measuring) |

## What the research says

- **Verify each step before you build on it.** In one large study, agents completed 95% of requests given alone, but only 66–84% of requests inside a chain. A request built on broken code failed about twice as often.
- **More agents are not faster by default.** In the largest comparison found, parallel agents made the average run slower in 14 of 15 cases.
- **"Done" needs proof.** In a sample of 435 work reports by agents, 37% had at least one false or unsupported claim.
- **Summaries lose rules.** When a long conversation is compacted, the task usually survives, but many instructions on how to work do not.
- **The main case is still open.** No study was found on long, approved plans in a large existing code base.

Sources, limits and disagreements are in the [research notes](docs/research/README.md).

## Find your way

| If you want to… | Read |
|---|---|
| learn the basic ideas | [Concepts](docs/concepts.md) |
| see one run from start to end | [A complete example](docs/example.md) |
| install and use the skill | [Install the skill](#install-the-skill) |
| choose how to run a plan | [Choosing](docs/method/choosing.md) |
| see the whole method | [The method](docs/method/README.md) |
| check that a plan is ready | [Plan readiness](docs/method/plan-readiness.md) |
| compare loops, script chains and nested coordinators | [Patterns](docs/method/patterns.md) |
| hand over by hand or automatically | [Context and hand-over](docs/method/context.md#automatic-hand-over) |
| work from Windows and WSL on one computer | [Several systems](docs/method/several-systems.md) |
| save time and tokens | [Saving time and tokens](docs/method/time-and-tokens.md) |
| leave a run alone overnight | [Unattended runs](docs/method/unattended-runs.md) |
| know if parallel agents will help | [Parallel work](docs/method/parallel-work.md) |
| use Claude Code features well | [Claude Code](docs/harnesses/claude-code.md) |
| see the evidence | [Research notes](docs/research/README.md) |
| understand a term | [Glossary](GLOSSARY.md) |
| know the aim and limits of the project | [Vision](docs/vision.md) |

The [documentation index](docs/README.md) lists every part and shows how they depend on each other.

## Questions

**Who is it for?** Developers who already use an AI coding agent, write a plan before they code, and want better control over quality, time and cost.

**Do I need Claude Code?** No. The method names no product. Only the exact commands are specific, and [this page](docs/harnesses/README.md) says what to look for in another harness.

**Do I need to install something?** Only if you want the command `/plan-run`: then you [copy one folder](#install-the-skill). The pages and templates are Markdown files. The scripts need Python 3.9 or later and no packages.

**Does it work on Windows, Linux and macOS?** The tests run on all three, and we tried them in WSL too. The skill was tried on Windows and in WSL, not on macOS. Real sessions with `run_units.py` were tried only on Windows. If you use Windows and WSL on one computer, read [several systems](docs/method/several-systems.md): one clone for each system avoids most problems.

**Can it run alone during the night?** The parts exist: [a checklist](docs/method/unattended-runs.md) and a script that starts one session for each unit. The script is new, so use it with you nearby first. It is not a security boundary: you need a container, a virtual machine or a cloud session around it, also on Windows. See [security](SECURITY.md).

**Which way is the best?** None is the best for every job. The usual starting point is one writer, a check after every unit and state on disk.

**Can the agent choose alone?** Yes, if you ask it. Three things always need your yes: several agents that write at once, work without you, and the start of a script that opens sessions.

**Does it help me write the plan?** Only in part: [plan readiness](docs/method/plan-readiness.md) says what a plan needs and how much review is enough. For a full workflow in Claude Code, from idea to approved plan and final review, see [ClaudeHarness](https://github.com/StefanoZaghi1987/ClaudeHarness).

## Contribute

Corrections, better sources and reports from real use are welcome, failures included. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[Apache-2.0](LICENSE)
