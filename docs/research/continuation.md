# Who or what can continue the work when one context or unit ends, and when is each option right?

Researched: 2026-12-22

## Short answer

No study compares these eight options directly, so the choice rests on documented behaviour plus indirect evidence. The most solid result is about the hand-over, not about who starts the next unit: a successor that gets the repository plus notes needs much less work than one that gets the repository alone. The second is that "done" claims are often wrong, and a model that only reads the transcript is a weak judge of them. So the safest default is: any continuer may start the next unit, but a command result (tests, build, a clean git state) decides that the last one is finished. Confidence: moderate on hand-over and false completion, low on ranking the options.

Terms: a *unit* is one planned piece of work. A *headless run* is a run started from a script, without a chat window (`claude -p`, `codex exec`).

## Findings

### The eight options, as documented

Strength: documented behaviour for Claude Code, except the rows and cells marked "inference".

| Option | What starts the next unit | What passes over | On failure | When the user can step in | How it stops |
|---|---|---|---|---|---|
| Person | The person (inference) | What is on disk, plus what they type (inference) | They see it and decide (inference) | Always (inference) | They stop (inference) |
| Main agent as coordinator | The model, turn by turn [S1] | Results return to its own context [S1] | It can retry or resume a subagent [S2] | Any turn (inference) | The model judges the work done [S3] |
| Completion notice of a background subagent | The subagent ends; its report arrives as a new turn [S2][S3] | The final report | An API error marks it failed; the notice carries its last output [S2] | While it runs; the main session stays free [S2] | `maxTurns` returns partial output, which can be resumed [S2] |
| Goal condition (`/goal`) | A small model says "not yet met" after a turn [S3] | The same conversation | Some errors clear the goal; others retry up to three times or pause it [S3] | Any message; `/goal clear` [S3] | Met, impossible, or a limit you wrote in the condition [S3] |
| Timed loop (`/loop`) | The clock, only while the session is open and idle [S4] | The same conversation | Missed runs are not caught up [S4] | Between runs (inference) | You cancel it, the model ends a self-paced loop, or it expires after 30 days [S4] |
| Script with headless runs | Your code | Only files, or the old conversation with `--resume` [S5] | Your code decides (inference) | Between runs (inference) | Your code; also `--max-turns` and `--max-budget-usd` [S6] |
| Scripted workflow | A script run by the harness [S1] | Script variables [S1] | A failed agent becomes `null` inside parallel steps; a relaunch reuses saved results [S1] | No input mid-run, except permission prompts [S1] | The script ends; 1,000 agent calls at most [S1] |
| Agent team | The lead assigns, or teammates claim tasks [S7] | Spawn prompt, messages, shared task list; not the lead's history [S7] | Teammates may stop on errors [S7] | You can message any teammate [S7] | The lead ends it; it may do so too early [S7] |

Some details matter in practice:

- A goal keeps one session going. It does not start a fresh context, so compaction (replacing old messages with a summary) can still happen (inference from [S3]).
- A workflow does not go on by itself after you leave the session. It can be relaunched in the *same* resumed session; a fresh session starts over [S1].
- When a workflow agent stalls and restarts, files changed by the first attempt stay changed [S1]. So units should be safe to run twice (inference).
- A headless run stops leftover background subagents after 10 idle minutes by default, and can still exit with code 0. Exit code 0 is therefore not proof of completion [S5].
- Cloud scheduled tasks start each run from a fresh clone [S8], so uncommitted local work is missing (inference).
- Agent teams are experimental, off by default, and need an interactive session. After exit and resume, in-process teammates stay stopped [S7].

Codex has close equivalents: `codex exec resume` for scripts [S9], `/goal` [S10], and scheduled tasks that start a new chat or return to the same one [S11].

### Notes on disk make hand-over much cheaper

*Strength: moderate to strong for effort, weak to moderate for final success.*

One study interrupted coding agents and let a second agent take over. It used 75 SWE-bench Verified tasks, 181 interruption points and 2,172 runs. The models were open-weight (Qwen3.6-27B, Gemma 4 31B, Devstral Small 2). Compared with the repository alone, adding a trace or notes cut median agent steps by 20–59% and prompt tokens by 42–63% [S12].

Success rates improved less. Gains from notes were not statistically significant for two of three successor models [S12]. Structured notes were not better overall than free summaries. Notes failed when they left out an exact test command or a warning, or when the successor trusted them too much [S12].

Limits: the authors test their own protocol, mostly with one run per case, on tasks rated at 15 minutes to 4 hours.

A second benchmark points the same way. After interruption, coding agents that continued from the saved repository state, with no history, reached 58–72% accuracy; from the initial state they reached 16–49%. Adding a summary helped at the 50% and 75% points (to 73% and 86%), but not at the 25% point [S13].

### Rules are lost more easily than progress

*Strength: moderate.*

A study of three frontier models in one harness found that progress survives compaction because the agent can read its files again. Rules that exist only in the conversation do not. On one benchmark, the first summary already dropped about a third of the rules. In real sessions, instructions on how to work and what not to do were dropped about six times more often than statements of what to build [S14]. In Claude Code, the project-root CLAUDE.md and unscoped rules are reloaded from disk after compaction [S15].

### False completion is common

*Strength: strong that it exists, moderate on how often.*

- In 435 sampled work reports from real coding sessions, 37% had at least one false or unsupported claim [S16]. In a separate set of problem claims, 69% overstated success. The sample is early adopters with public repositories; the authors say it is not a general rate.

### A model that reads the transcript is a weak judge

*Strength: moderate; indirect for `/goal`.*

The `/goal` evaluator does not run commands or read files. It judges only what the working agent has shown in the conversation [S3].

A workshop paper tested language-model judges that read agent transcripts. No setup passed AUROC 0.65 on one benchmark, and the best reached 0.54 on the other (0.5 is guessing) [S18]. Judges were misled by confident closing words. The tasks were customer service and app control, not repository work, and the authors leave open whether the result extends to open-ended code generation.

This does not show that `/goal` fails. A condition such as "`npm test` exits 0" puts hard evidence in the transcript, and the documentation recommends this form [S3]. A Stop hook (a script that runs when the agent wants to stop) can make the check deterministic [S3].

### Loops need a hard limit outside the model

*Strength: moderate that the problem exists; no good evidence on how often it happens in coding harnesses.*

A static analysis of 6,549 agent repositories confirmed 68 unbounded loops in 47 projects [S20]. It studied agent applications, not coding sessions.

The built-in limits differ. A workflow has a cap on agent calls [S1]. Headless runs have no turn limit by default [S6]. A limit in a goal condition is judged by the model, not enforced by a counter (inference from [S3]). A Stop hook is overridden after eight continuations in a row, but the count resets at each tool call, so it does not limit a loop that keeps using tools [S21].

### External loops can work, at a price

*Strength: vendor claim, single cases.*

Anthropic ran 16 agents in endless shell loops, each session in a fresh container. State was in git, progress files and small lock files for claimed tasks. The result was a 100,000-line compiler, after nearly 2,000 sessions and just under $20,000 [S22]. The author stresses that the "task verifier" must be "nearly perfect". This was a new project with strong external test suites, not a change to an old code base.

An agent team uses about 7 times the tokens of a standard session when teammates run in plan mode [S23].

### People step in by interrupting, not by approving each step

*Strength: moderate, vendor data on its own product.*

Experienced Claude Code users let more run without approval, but interrupt more often: about 9% of turns, against 5% for new users [S24]. So being able to break in may matter more than approving every step (inference).

## What this means for choosing a run shape

All of this section is inference.

| Situation | Reasonable continuer |
|---|---|
| Next unit depends on a judgement, or the plan may be wrong | Person |
| A few dependent units, user nearby | Main agent as coordinator, with completion notices |
| One unit with a clear command that proves success | Goal condition, with a turn limit |
| Waiting for something outside, such as CI | Timed loop |
| Many units in sequence, each needing a clean context, over hours | External script with headless runs |
| Many similar, independent units in one sitting | Scripted workflow |
| Units that need discussion between workers | Agent team; rarely right for an approved plan |

These can be combined: a script starts one run per unit, and a person reviews after each group.

**What must be on disk before a unit ends:**

1. The approved plan, with a status for each unit that only changes after its check passes.
2. A commit for each finished unit.
3. A short progress note: what changed, the exact check command and its result, failed attempts, open doubts, next step.
4. Standing rules, in a file that is loaded at every start.

**What the next unit should do first:** read the plan, the note and the git log, then run the check again. It should treat the note as a claim to verify. This follows [S12] and [S16].

**Before any unattended continuation, set three limits outside the model:** a maximum number of units or attempts, a budget or time limit, and a stop when two attempts bring no progress.

## Disagreements and limits

- **Fresh context or one long session?** Anthropic first called context resets essential for Sonnet 4.5, then dropped them with Opus 4.5 [S19]. For two models with 1M-token windows, the compaction threshold made no measurable difference on benchmarks [S14]. So the need for a fresh context per unit may be shrinking (inference).
- No source measures these options on long changes in an existing code base, which is the main use here.

## To test ourselves

1. Does `/goal` accept a false "tests pass" statement when no test output is in the transcript?
2. For one real unit, how many tokens does a fresh successor need with git only, and with git plus a progress note?
3. After a forced stop in the middle of a unit, does the next headless run notice the half-finished work?

## Sources

All pages were read on 2026-12-22. "Raw text" means the downloaded page was searched or read in relevant parts, not always from start to end.

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [Claude Code: dynamic workflows](https://code.claude.com/docs/en/workflows) | Live page | Raw text | Official documentation |
| S2 | [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents) | Live page | Raw text | Official documentation |
| S3 | [Claude Code: goal](https://code.claude.com/docs/en/goal) | Live page | Raw text | Official documentation |
| S4 | [Claude Code: scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks) | Live page | Raw text | Official documentation |
| S5 | [Claude Code: headless mode](https://code.claude.com/docs/en/headless) | Live page | Raw text | Official documentation |
| S6 | [Claude Code: CLI reference](https://code.claude.com/docs/en/cli-reference) | Live page | Raw text | Official documentation |
| S7 | [Claude Code: agent teams](https://code.claude.com/docs/en/agent-teams) | Live page | Raw text | Official documentation |
| S8 | [Claude Code: cloud scheduled tasks](https://code.claude.com/docs/en/routines) | Live page, research preview | Raw text | Official documentation |
| S9 | [Codex: non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) | Live page | Raw text | Official documentation |
| S10 | [Codex: long-running work](https://learn.chatgpt.com/docs/long-running-work) | Live page | Raw text | Official documentation |
| S11 | [Codex: scheduled tasks](https://learn.chatgpt.com/docs/automations) | Live page | Raw text | Official documentation |
| S12 | [KC and Budathoki, Handoff Debt](https://arxiv.org/abs/2606.02875) | v2, 2026-08-30 | Raw text | Preprint |
| S13 | [CompAct-Bench](https://arxiv.org/abs/2611.25673) | v1, 2026-11-19 | Raw text | Preprint, university and Tencent |
| S14 | [Benchmarks Are Surprisingly Compaction-Friendly](https://arxiv.org/abs/2610.31778) | v2, 2026-11-20 | Raw text | Preprint |
| S15 | [Claude Code: context window](https://code.claude.com/docs/en/context-window) | Live page | Raw text | Official documentation |
| S16 | [Yang et al., Unfaithful Work Reports by Coding Agents](https://arxiv.org/abs/2611.25760) | v2, 2026-11-20 | Raw text | Preprint, Peking University and Microsoft |
| S18 | [Advani, From Confident Closing to Silent Failure](https://arxiv.org/abs/2606.09863) | v1, 2026-06-01 | Raw text | Workshop paper, ICML 2026 |
| S19 | [Anthropic: Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) | 2026-03-24; uses Opus 4.5 and 4.6 | Raw text | First-party engineering post |
| S20 | [When Agents Do Not Stop](https://arxiv.org/abs/2607.01641) | v1, 2026-07-02 | Raw text | Preprint |
| S21 | [Claude Code: hooks reference](https://code.claude.com/docs/en/hooks) | Live page | Raw text | Official documentation |
| S22 | [Anthropic: Building a C compiler](https://www.anthropic.com/engineering/building-c-compiler) | 2026-02-05 | Raw text | First-party engineering post |
| S23 | [Claude Code: costs](https://code.claude.com/docs/en/costs) | Live page | Raw text | Official documentation |
| S24 | [Anthropic: Measuring agent autonomy](https://www.anthropic.com/research/measuring-agent-autonomy) | 2026-02-18 | Raw text | First-party usage study |

## Not verified

Leads not used as evidence. Not opened, unless stated:

- [Thoughtworks Radar: Ralph loop](https://www.thoughtworks.com/radar/techniques/ralph-loop): opened, but it is opinion without data.
- [How Context Compaction Methods Shape a Coding Agent's Task Continuity](https://arxiv.org/abs/2611.38421): closer to the question of where a context ends.
- [CompactionBench](https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench): same reason.
- [Agents of Chaos](https://arxiv.org/abs/2602.20021): said to report resource-consuming loops between agents.
- [Building Effective AI Coding Agents for the Terminal](https://arxiv.org/abs/2603.05344): said to describe detection of repeated identical tool calls.
- [SpecBench](https://arxiv.org/abs/2605.21384) and [LongCLI-Bench](https://arxiv.org/abs/2602.14337): downloaded, not read.
- [Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): refused by the fetch policy, so not used as a source. The source number S17 is left out for this reason.
