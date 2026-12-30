# Harness pages

The [method](../method/README.md) does not depend on one product. An adapter page translates it into the commands, settings and limits of one harness.

| Harness | Page | Last checked |
|---|---|---|
| Claude Code | [claude-code.md](claude-code.md) | 2026-12-23, version 2.1.357 |

Other harnesses have no page yet. The [portability note](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/portability.md) compares the main functions of Codex CLI, Gemini CLI, Grok Build, Copilot CLI and OpenCode. Use it to see what may be missing, then check the documentation of your version.

A ready boundary exists for Claude Code: [`run_isolated.py`](claude-code.md#a-run-in-a-container-with-run_isolatedpy) starts a run in a container. For another harness, look for the same function: a container, a virtual machine or a cloud session.

## If your harness has no page

Look for these functions. If one is missing, use the simpler solution.

| The method needs | If it is missing |
|---|---|
| A fresh context for a unit | Start a new session by hand, from the state file |
| A worker with its own context | Use `session-chain` |
| A run started from a script | Start each session yourself |
| A reviewer that cannot write | Review in a new session, then check that no file changed |
| A separate folder for each writer | Create Git worktrees yourself, or use one writer |
| A limit on turns, money or time | Set a timer outside the harness, and stay near |
| A refusal instead of a question for permissions | No unattended work |

## What an adapter page contains

1. The date of the last check and the version.
2. Basics: instruction file, skill folder, settings and their order, models and effort.
3. The four choices: context, continuation, verification, parallel work. Give exact commands and limits.
4. Unattended runs: permissions, isolation (also on Windows), limits, behaviour at a usage limit.
5. State and recovery: what survives, and how to resume.
6. Other models and providers.
7. Measuring: where each number comes from.
8. Combinations to avoid.

Say what a subagent inherits, how many layers are possible, and how "read-only" is enforced. Put the sources in a research note and link to it.

## When a harness changes

1. Read the release notes from the version on the page to the current one.
2. Check the numbers, defaults and names on the page. They change most often.
3. Correct the research note and its source first, then the page, then the date and version in both and in the table above.
4. Change the method only if the new fact changes a **reason**, not only a command.

A page that has not been checked for three months is a starting point, not a reference. The three months are a judgement.
