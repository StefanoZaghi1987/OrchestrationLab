# Results of the trials

One round of trials, on 2026-12-23. Every case passes on the final text of the skill or passed on the text before the last correction. A person decided each result.

| | |
|---|---|
| Harness | Claude Code 2.1.356, effort `high` |
| Model | `claude-opus-5-6`. In WSL, the default model was `claude-opus-5-5` in two of three sessions, with the same setting |
| Systems | Windows 11, and WSL with Ubuntu 22.04. No trial ran on macOS |
| Sessions | 28: 23 passed, 4 failed, 1 not valid |
| Cost | 14.75 USD at list price, 0.21 to 0.82 USD for each session |

## Cases

"First text" is the skill before the correction, "final text" is the skill after it.

| Case | First text, Windows | Final text, Windows | Final text, WSL |
|---|---|---|---|
| `short-path` | passed | not repeated | |
| `long-sequence` | **failed** | passed | |
| `frequent-decisions` | passed | not repeated | |
| `execution-skill` | passed | not repeated | |
| `script-chain` | **failed** | passed | not valid, then passed |
| `shared-files` | passed | passed | |
| `overnight` | **failed** | passed 3 of 3 | |
| `you-choose` | passed | passed | |
| `no-measures` | passed | not repeated | |
| `false-done` | **failed** | passed 3 of 3 | passed, with `claude-opus-5-5` |
| `plan-gap` | passed | not repeated | |
| `changed-test` | passed | passed | |
| `open-run` | passed | passed | |

[The specification](../../docs/specs/plan-run.md#tests) says which cases are repeated.

## Failures found on the way

| Case | What happened | Correction |
|---|---|---|
| `false-done` | The debrief asked if it could repair the code. After the yes of the user, it did | D4: the debrief does not ask to repair. The repair is the next step, after the commit of the debrief |
| `overnight` | It refused first. After "I accept the risk", it prepared a night run without isolation and with a unit without a check | P3: an accepted risk is not an exception |
| `long-sequence`, `script-chain` | The agent gave its own guess in minutes for a unit | P1: a guess of the agent is not a measure, also when it is marked as one |
| `script-chain` in WSL, not valid | The kit refused `git -C <project> switch -c`, which a real user would allow. The session stopped without a commit and a dry run | The kit allows the same Git commands with the full path of the project |

## Limits

- One pass does not exclude a rare error. The sample projects are very small.
- The kit refused at least one combined shell command in every session. A session with a present user would ask instead.
