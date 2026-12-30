# Documentation

Start here if you do not know which page you need. Each fact has one home, so the pages are short and link to each other.

## Choose your path

**You are new to AI coding agents**

1. [Concepts](concepts.md): agents, context, tokens, subagents and checks, one idea at a time.
2. [The method](method/README.md): how these ideas become a way of working.
3. [A complete example](example.md): one run from the plan to the final report.

**You have a plan to run now**

1. [Install the package](../README.md#install-the-package): `/plan-run` applies the method for you. Or read the pages below.
2. [Choosing how to run a plan](method/choosing.md): from the facts to a choice.
3. [Templates](../templates/README.md): the files for the run.
4. [Claude Code](harnesses/claude-code.md), or [what to look for in another harness](harnesses/README.md): the exact commands.

**You want to leave a run alone**

1. [Unattended runs](method/unattended-runs.md): what a run needs before nobody watches.
2. [Claude Code](harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy): the exact commands for a run alone in a container.

**You know the basics and want to compare ways of working**

1. [Run shapes](method/run-shapes.md): how contexts and roles are organised.
2. [Patterns](method/patterns.md): loops, script chains, layered coordinators, and how to combine them.
3. [Context and hand-over](method/context.md): when to end a context, and what can be automatic.

**You want to know why**

1. [The method](method/README.md): principles, choices and the course of a run.
2. [Research notes](research/README.md): the evidence, its limits and where it disagrees.

**You want to contribute**

1. [Vision](vision.md): the goal, the priorities and what stays outside.
2. [Roadmap](roadmap.md): next steps and open hypotheses.
3. [Contributing](../CONTRIBUTING.md): rules for pages and research notes.

## How the parts depend on each other

```mermaid
flowchart LR
    R["Research notes<br/>what is known"] --> M["Method<br/>what to do, and why"]
    M --> H["Harness pages<br/>exact commands"]
    M --> T["Templates<br/>files for a run"]
    M --> S["Skill plan-run<br/>choose and report"]
    H --> S
    H --> K["Tools<br/>run_units, run_isolated,<br/>measure_runs"]
    T --> S
    T --> U["Real jobs"]
    K -.-> U
    S -.-> U
    U -. new evidence .-> R
```

An arrow means "is the base of". When a fact changes, correct the note first, then follow the arrows. A dotted arrow has not happened yet on real work.

## All folders

| Folder or file | Content | Changes when |
|---|---|---|
| [concepts.md](concepts.md) | The basic ideas, explained in order | An explanation is not clear |
| [example.md](example.md) | One invented run, step by step | The method or a template changes |
| [method/](method/README.md) | The method, one topic per page. It names no product | A reason changes |
| [harnesses/](harnesses/README.md) | Commands, limits and versions of one harness | The product changes |
| [research/](research/README.md) | Evidence, one question per note | A better source appears |
| [specs/](specs/plan-run.md) | What a tool or skill of this repository must do: [the skill `plan-run`](specs/plan-run.md), [the isolated run](specs/isolated-run.md) and [the compaction defence](specs/compaction-defence.md) | The user approves a change |
| [decisions/](decisions/ADR-001-separate-repository.md) | Decisions that are hard to reverse, and their reasons. On the isolated run: [one contract for every engine](decisions/ADR-002-one-contract-for-every-engine.md), [one stream for the input](decisions/ADR-003-one-stream-for-the-input.md) and [the login in memory](decisions/ADR-004-the-login-on-the-stream-in-memory.md). On the compaction defence: [the words stay in the conversation](decisions/ADR-005-the-compaction-defence-keeps-the-words.md) | A new decision is taken |
| [tools/](harnesses/claude-code.md) | Scripts for Claude Code. How to use them is on the harness page | The product changes, or use shows a problem |
| [skills/](../README.md#install-the-package) | The package `plan-run`: the skill, the context alarm, the compaction defence and the scripts | The method, a template or a script changes |
| [trials/](../trials/plan-run/README.md) | Trial cases of the skill, the script that runs them, and the [results](../trials/plan-run/results.md) | The skill gets a new rule, or a case is not clear |
| [CHANGELOG.md](../CHANGELOG.md) | What changed in each release of the package | A release is made |
| [SECURITY.md](../SECURITY.md) | What the scripts can do on your computer, and how to report a problem | A script changes |
| [vision.md](vision.md) | Goal, priorities and limits of the project | The goal changes |
| [roadmap.md](roadmap.md) | Next steps, hypotheses, ideas | A step is finished |

Words with a special meaning are in the [glossary](../GLOSSARY.md).
