# OrchestrationLab

[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FStefanoZaghi1987%2FOrchestrationLab%2Fmaster%2Fskills%2Fplan-run%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=blue)](https://github.com/StefanoZaghi1987/OrchestrationLab/releases/latest)
[![check](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml/badge.svg)](https://github.com/StefanoZaghi1987/OrchestrationLab/actions/workflows/check.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**Choose how to run an implementation plan with AI coding agents, based on evidence and not on habit.**

You have an approved plan and an AI coding agent such as Claude Code. Should you use one long session, or a clean session for each step? Subagents? Several agents in parallel? A run during the night? Each choice changes the quality of the code, the time and the tokens you spend.

OrchestrationLab helps you, or your agent, to make that choice, to run the plan and to check the result. In Claude Code:

```text
/plugin install plan-run --marketplace StefanoZaghi1987/OrchestrationLab
```

Then start a new session in your project and write `/plan-run:plan-run docs/plan.md`. [Other ways to start](#quick-start)

It contains:

- **a skill**, `plan-run`, that applies the method in your project with one command;
- **small tools** that build the units of a plan one after the other, also alone in a container with a closed network, and warn when a session is too long;
- **a method** in short pages, which does not depend on one product;
- **exact commands** for [Claude Code](docs/harnesses/claude-code.md), the first harness covered in detail;
- **research** on what is known, with sources and limits.

The priorities are always the same: quality first, then time, then tokens.

> **What is proved, and what is not.** The method and the templates were used on one real job. The skill and the tools were tried on small examples only: no real plan and no real night yet. There is no proof that all this saves time or tokens. [Details](#what-works-today-and-what-comes-next)

**Contents:** [Quick start](#quick-start) · [How it works](#how-it-works) · [Three ways to run a plan](#three-ways-to-run-a-plan) · [Patterns](#patterns-loops-scripts-and-coordinators) · [Hand-over](#when-the-context-is-full) · [Tools](#tools) · [Today and next](#what-works-today-and-what-comes-next) · [Research](#what-the-research-says) · [Find your way](#find-your-way) · [Questions](#questions)

## Quick start

Choose one of three ways: [install the package](#install-the-package), [ask your agent without it](#ask-your-agent-without-the-skill), or [read the method on your own](#on-your-own).

### Install the package

One package contains everything: the skill, the [context alarm](#tools), the compaction defence, the scripts and the pages that they need. It works without this repository.

```mermaid
flowchart LR
    S["Sources<br/>docs, templates, tools"] -- "build_skill.py" --> P["Package<br/>skills/plan-run"]
    P --> A["Plugin,<br/>from this repository"]
    P --> B["plan-run.zip,<br/>from the release"]
    A --> C["You, in all<br/>your projects"]
    B --> D["One project, with the<br/>same version for everyone"]
```

| | As a plugin | As a folder in one project |
|---|---|---|
| Choose it when | You use Claude Code and want it everywhere | The team, or Windows and WSL, must have the same version, or you use another harness |
| Command | `/plan-run:plan-run` | `/plan-run` |
| Update | Two commands | Replace the folder |

Choose **one** way. With both, the skill appears twice. The pages of this repository write the short name `/plan-run`.

**As a plugin,** in a session of Claude Code 2.1.333 or later:

```text
/plugin install plan-run --marketplace StefanoZaghi1987/OrchestrationLab
```

To update it, or to remove it, in a terminal:

```shell
claude plugin marketplace update orchestration-lab
claude plugin update plan-run@orchestration-lab

claude plugin uninstall plan-run@orchestration-lab
```

**As a folder in one project,** download [`plan-run.zip`](https://github.com/StefanoZaghi1987/OrchestrationLab/releases/latest/download/plan-run.zip) and extract it in `.claude/skills/`. In the root of your project, on Linux, WSL or macOS:

```shell
mkdir -p .claude/skills
curl -fLO https://github.com/StefanoZaghi1987/OrchestrationLab/releases/latest/download/plan-run.zip
unzip plan-run.zip -d .claude/skills && rm plan-run.zip
```

In PowerShell:

```powershell
New-Item -ItemType Directory -Force .claude/skills
Invoke-WebRequest https://github.com/StefanoZaghi1987/OrchestrationLab/releases/latest/download/plan-run.zip -OutFile plan-run.zip
Expand-Archive plan-run.zip .claude/skills; Remove-Item plan-run.zip
```

Commit the folder. Claude Code asks if you trust the project, and loads the alarm only after your yes. **To update,** delete the folder `.claude/skills/plan-run` and extract the new file. **To remove it,** delete the folder. The release also has the file `SHA256SUMS`, to check the download.

The [changelog](CHANGELOG.md) says what changed. Finish an open run before an update, or read the changelog first.

| Part | After the installation |
|---|---|
| Skill `/plan-run` | Ready in a new session |
| Context alarm | On, without any setup. [Change the limit or turn it off](docs/harnesses/claude-code.md#the-context-alarm) |
| Compaction defence | On, without any setup. [Turn it off](docs/harnesses/claude-code.md#the-compaction-defence) |
| `run_units.py`, `run_isolated.py`, `measure_runs.py` | Ready, but they never start alone. A script that opens paid sessions needs your command. The preflight writes the exact command for you |

Then you write:

| You write | You get |
|---|---|
| `/plan-run docs/plan.md` | **Before the run:** a check of the plan, the open questions, two or three ways to work, and a record of your choice |
| `/plan-run` | The state of an open run and how to continue it, or a search for a plan |
| `/plan-run debrief` | **After the run:** each check again, what is proved and what is not, and the decisions for you |

The skill does not build the units and does not push.

### Ask your agent, without the skill

Clone this repository next to your project:

```shell
git clone https://github.com/StefanoZaghi1987/OrchestrationLab.git
```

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
| [Steered session](docs/method/patterns.md#steered-session) | You and one agent, in one conversation |
| [Goal loop](docs/method/patterns.md#goal-loop) | The agent goes on until a condition is true |
| [Clean start for each unit](docs/method/patterns.md#clean-start-for-each-unit) | You open a new session after each verified unit |
| [Script chain](docs/method/patterns.md#script-chain) | A script starts one session for each unit, and checks the result |
| [One coordinator](docs/method/patterns.md#one-coordinator) | An agent gives each unit to a fresh worker |
| [Layered coordinators](docs/method/patterns.md#layered-coordinators) | A coordinator for each group of units, under a main session |
| [Script with short coordinators](docs/method/patterns.md#script-with-short-coordinators) | A script for order and limits, short coordinators for decisions |
| [Scripted fan-out](docs/method/patterns.md#scripted-fan-out) | Many similar, independent units at once |

[Patterns](docs/method/patterns.md) explains each one, [compares them side by side](docs/method/patterns.md#the-patterns-side-by-side), helps you choose, and shows how to combine them.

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

For Claude Code. The Python scripts need no packages, and nothing here changes your settings. On Linux and WSL, write `python3` if `python` is missing.

| Tool | Use it to | Start |
|---|---|---|
| [`run_units.py`](docs/harnesses/claude-code.md#a-chain-of-sessions-with-run_unitspy) | build the units of a plan in new sessions, by unit or by group, with a check after each session and a log | In your project: `python <path to OrchestrationLab>/tools/run_units.py docs/runs/NAME --check "COMMAND"` |
| [`run_isolated.py`](docs/harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy) | do the same in a container with a closed network, while you are away | After the [once-only setup](docs/harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy): `python <path to OrchestrationLab>/tools/run_isolated.py docs/runs/NAME --check "COMMAND"` |
| [Context alarm](docs/harnesses/claude-code.md#the-context-alarm) | tell Claude to finish its unit and save the state when the context becomes large | By itself, with the package |
| [`measure_runs.py`](docs/harnesses/claude-code.md#measuring) | count tokens and time of past sessions | `python <path to OrchestrationLab>/tools/measure_runs.py ~/.claude/projects/FOLDER`, with [the folder of your project](docs/harnesses/claude-code.md#measuring) |

The scripts do not push. The sessions of `run_units.py` are told not to, but only branch protection or the container prevents it.

## What works today, and what comes next

| You want to… | Today | Next |
|---|---|---|
| choose how to run a plan | One command, [`/plan-run`](#install-the-package). Without the skill, your agent reads [one page](docs/method/choosing.md) | The first use of the skill on a real plan |
| build the units one after the other, without starting each one | [`run_units.py`](#tools), with you nearby: one session for each unit, or [one short coordinator for each group](docs/harnesses/claude-code.md#groups-with-a-short-coordinator) | More real jobs |
| let the backlog decide the next task | `run_units.py --backlog`, for [Backlog.md](docs/harnesses/claude-code.md#units-from-a-backlog) | The first use on a real backlog |
| know when a session is too long | The [context alarm](#tools), on after the installation. It rang once in a real long session | More long sessions |
| get a report that you can check | `/plan-run debrief`, which runs the checks again, or the [debrief template](templates/debrief.md) | The first use of the skill on a real plan |
| leave a run alone at night | [`run_isolated.py`](#tools), a container with a closed network, and [a checklist](docs/method/unattended-runs.md). Tried without a real model | A short attended run with a real login, then a first night |
| know that all this saves time and tokens | No proof yet, only [evidence from others](docs/research/README.md) | More real jobs, with measures |

The [roadmap](docs/roadmap.md) has the order and the open questions.

**What was tried:** [19 small cases](trials/plan-run/results.md) of the skill in Claude Code, on Windows. The skill and its pages changed after them, and the released text was not tried in full. No trial of the skill ran on macOS: there, only the automatic tests of the scripts run.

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
| install and use the skill and the tools | [Install the package](#install-the-package) |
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

**Do I need to install something?** Only if you want the skill: then you [install one package](#install-the-package). The pages and templates are Markdown files. The scripts need Python 3.9 or later and no packages. Only a run in a container needs an engine: Docker or Podman.

**Does it work on Windows, Linux and macOS?** The tests of the scripts are made for all three, and we ran them in WSL too. The skill was tried on Windows, not on macOS. Real sessions with `run_units.py` were tried only on Windows. If you use Windows and WSL on one computer, read [several systems](docs/method/several-systems.md): one clone for each system avoids most problems.

**Can it run alone during the night?** The parts exist: [a checklist](docs/method/unattended-runs.md), a script that starts the sessions, and a container around it. See the table above for what was tried. Start with a short run with you nearby. The project must build and pass its checks in Linux. See [security](SECURITY.md) for what the container does not prevent.

**Which way is the best?** None is the best for every job. The usual starting point is one writer, a check after every unit and state on disk.

**Can the agent choose alone?** Yes, if you ask it. Three things always need your yes: several agents that write at once, work without you, and the start of a script that opens sessions.

**Does it help me write the plan?** Only in part: [plan readiness](docs/method/plan-readiness.md) says what a plan needs and how much review is enough. For a full workflow in Claude Code, from idea to approved plan and final review, see [ClaudeHarness](https://github.com/StefanoZaghi1987/ClaudeHarness).

## Contribute

Corrections, better sources and reports from real use are welcome, failures included. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[Apache-2.0](LICENSE)
