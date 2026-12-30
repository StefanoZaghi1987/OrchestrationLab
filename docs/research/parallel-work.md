# When does running coding agents in parallel really save time without losing quality?

Researched: 2026-12-22

## Short answer

Only sometimes, and it is not a safe default. In the largest direct comparison, letting an agent run parallel sub-agents made the average run **slower** in 14 of 15 cases and used 1.41 to 3.31 times the tokens [S1]. Where time was saved, the usual gain was about 1.2 to 2 times, not "four agents, four times faster" [S3][S4][S5]. My inference: savings are likely only when the work splits into parts with separate files, few dependencies and a strong shared test suite. Read-only helpers carry less risk than parallel writers.

Confidence: **moderate** that parallel writing should be opt-in; **low** for any exact speed-up on long changes to existing code. Almost all measurements come from new programs or small fixes, and none counts human time.

## Findings

### 1. Wall time often does not fall (moderate to strong)

| Study | Setup | Time, several agents against one | Quality | Cost |
|---|---|---|---|---|
| Li et al. [S1] | Codex, Claude Code, Kimi Code; 354 tasks, one run per mode | Slower in 14 of 15 averages; faster on 102 of 366 tasks solved in both modes | Solved tasks: −11.9 to +2.3 points overall | 1.41–3.31x tokens |
| Lyu et al. [S2] | Codex, three model generations; 30 random tasks per benchmark | 19 against 27 min on one benchmark; 40 against 39, 24 against 18 and 52 against 61 min on the other | +1.2 to +4.7 points | 2.6–3.8x |
| Vals, app building [S3] | 50 new apps, one run each | GPT 6 Sol: 28 against 38 min at max effort. Opus 5.5: 27 against 20 min at medium, 174 against 75 at max | One of four gains was significant | 1.8–5.1x |
| Vals, team speed [S4] | Four Gemini agents, 76 tasks | 1.2–1.3x sooner to the same score; 1.3–1.8x on software tasks | Within 3 points | About 3x tokens |
| Geng and Neubig [S6] | Manager plus 2 or 4 writers, own tool | Slower in all six comparisons, for example 1,583 against 693 s | +3.6 to +25.6 points | 1.7–4.3x |
| Yang et al. [S5] | Own scheduler, GPT-5-mini, 28 small new projects | 1.81x and 2.10x faster | +11.3 and +14.0 points | 28–35% lower |

The last row is the best result, but it is the authors' own tool, with a small model and an average pass rate of only 34% on the harder set. Its timing excludes testing. In the same study, Claude Code agent teams were the fastest option on the harder set, with the **lowest** pass rate: 16.3%, against 20.1% for one agent [S5].

### 2. Task type matters: long work may gain, short work may lose (moderate)

On 100 small issue fixes in existing repositories, Claude Code fell from 83% to 59% solved with its parallel mode, and Codex stayed at 71%. On the longest tasks, Claude Code rose from 7.1% to 21.4% (28 tasks), but took 91.5 minutes instead of 74.8 [S1]. So the gain there was quality, not time.

Two other studies also found no multi-agent advantage on issue fixing [S7][S8].

### 3. Much of the benefit comes from helpers that do not write (moderate)

In one set of 30 runs in [S2], the main agent started 331 subagents. Only two wrote a product file; the others mostly probed the program to be rebuilt. So "subagents help" does not mean "parallel writers help". OpenAI's documentation also advises starting with read-heavy tasks and being more careful with parallel writing [S9]. Helpers still have a price: too many of them can use up the time budget [S1].

Counter-evidence: in long runs on three hard tasks, subagents did write modules, and the group was ahead at equal time. But it broke its own code more often and more severely than the single agent did [S2].

### 4. More writers is not better (moderate; small samples)

- With one manager, quality rose from 2 to 4 writers and fell at 8. In one example, the pass rate went from 92.1% with 4 writers to 44.3% with 8, when several writers received parts of the same file [S6].
- On 46 overlapping tasks, success fell from 68.6% with 2 agents to 46.5% with 3 and 30.0% with 4 [S10]. The models are older and the tasks were chosen to conflict.
- Counter-example: on open-ended speed optimisation, Opus 5.5 groups kept improving up to 32 agents. The strongest solo model got worse. This is a vendor study, and larger groups had more compute [S11].

Claude Code's documentation suggests 3 to 5 teammates [S12]. That is advice, not a measurement.

### 5. Isolation helps, but covers files only (moderate)

A *worktree* is a second working folder of the same Git repository, with its own branch. One study compared a worktree per writer with a shared folder plus instructions not to interfere. Scores were 63.3 against 55.5 on one benchmark and 59.1 against 56.1 on the other. On the first, one agent alone scored 57.2 [S6].

Shared-state and merge problems were the largest failure group in [S1]: 267 of 804 failure instances. One example was two agents using the same temporary folder. A worktree does not separate temporary folders, databases or ports (inference).

Documented Claude Code details:

- Agent teams do **not** put teammates in separate worktrees [S13].
- A new worktree starts from the remote default branch unless `worktree.baseRef` is set to `"head"`. Unpushed commits are therefore missing by default [S14].
- Dependencies must be installed and ignored files copied in each worktree [S14].

### 6. A clean merge does not prove that the result works (strong for the mechanism, unknown frequency)

*Textual conflicts* are overlapping edits that Git reports. *Semantic conflicts* merge cleanly but break behaviour.

- Textual: 19.8% of sampled pairs of simultaneous pull requests by the same agent conflicted, against 41.7% for pairs by different agents [S15]. They were not planned as parallel work.
- Semantic: when one side changed an interface that the other used, 97% of 108 constructed runs failed after a clean merge. A message describing the change recovered 82% [S16].
- Against alarm: only 1 of 834 runs on real, reviewed pull request pairs showed this failure. The authors say that neither rate estimates everyday frequency [S16].

Talking is not enough. Messages between agents reduced textual conflicts, but did not significantly improve success [S10].

### 7. Fixing interfaces first is sensible, but not proven alone (weak)

One system prepares a runnable base and stubs, and commits them before writers start [S6]. In [S10], conflicts were 29.4% when agents shared a plan in the first turn, against 51.5% otherwise; this is a correlation.

Against this: Opus 5.5 usually wrote a shared contract first in [S3], and its teams were still slower, with no significant quality gain. Missing contracts were only 5 of 804 failure instances in [S1]. I found no test that isolates the effect of interfaces-first.

### 8. Merge in small steps and test the combination (moderate for testing, weak for order)

GitHub's merge queue shows the established method: it tests each change together with the latest target branch and the changes ahead of it [S17]. In [S6], reviewing every round before integration gave the best pass rate (60.2%, against 55.1% with self-checks only), but took 3,689 s instead of 2,244 s.

I found no controlled comparison of merge orders.

### 9. Dependencies set a hard limit (moderate data, own calculation)

I found no measured "typical" parallel share for approved plans. As a proxy, I used the published structure table of 112 long tasks [S18] and divided the number of units by the length of the longest dependency chain. This gives the best possible speed-up with unlimited agents, equal units and free merging.

| Tasks | Count | Median units | Median limit |
|---|---|---|---|
| All | 112 | 11 | 2.5x |
| Plans of 5–30 units | 63 | 10 | 2.2x |
| Pull request histories of real repositories | 29 | 84 | 11.2x |

For the 5–30 unit group, three agents already reach the median limit. Large histories offer more, but they cover months of work. The limits are optimistic, because the graphs may miss dependencies [S18].

Agents' own plans can also be too parallel: the authors report that Claude Code and Codex mostly split work that was really serial [S18].

### 10. Human time is the largest gap (weak)

No study I found measured the human minutes needed to supervise and merge parallel writers. Vendor data on about 55,000 Claude Code developers shows that about 80% never ran more than two sessions at once in a month [S19]. This shows behaviour, not a proven limit. Among seven staff members in another study, more simultaneous agents went with higher estimated time savings, but causality is not established [S20].

## What this means for choosing a run shape

All of this section is inference from the findings.

**Default:** one writer, with read-only helpers for exploration, review and test analysis when they do not block the writer.

**Offer parallel writing only if all these conditions hold:**

1. **Enough parallel work.** Total work divided by the longest dependency chain is at least about 2.
2. **Large units.** Each unit is much longer than its setup, briefing, merge and test time.
3. **One owner per file.** This includes registries, lock files and migrations.
4. **Stable interfaces.** Shared types, signatures and rules are committed and tested before the split, and every worktree starts there.
5. **Real isolation.** Each writer has a worktree, plus its own temporary folder, port and test data where needed.
6. **A strong combined check.** A fast, reliable test suite covers the places where the units meet.
7. **A named integrator.** Units merge one at a time, in dependency order, with tests after each merge.
8. **Human capacity.** Someone can review the results when they arrive.
9. **Accepted cost.** The user accepts roughly 2 to 4 times the tokens.

Start with two writers; use three or four only if the plan's structure supports them. If a condition fails, run that part in sequence. A mixed shape is often natural: shared base first, independent units in parallel, then integration.

A simple estimate to show the user:

`parallel time = preparation + longest chain + merges and combined tests + expected repair + human waiting`

Split only if this is clearly below the single-writer time.

## Disagreements and limits

- [S1] finds mostly slower runs; [S4] and [S5] find faster ones. [S1] measures finish time, [S4] measures time to a shared score, and [S5] uses a dependency-aware scheduler.
- [S6] finds clear quality gains, while [S7] finds almost none with newer models. [S6] uses older models. In [S2], too, the gain on hard tasks shrank in the newest generation.
- Most studies have one to three runs per setup.
- No source tests an approved, detailed plan on a large existing code base with human review.

## To test ourselves

1. On one real plan with a parallel limit above 2: one writer against two writers in worktrees, at least three runs each. Record wall time, human minutes, tokens and defects after merge.
2. The same split with and without a committed interface step.
3. How often a unit passes alone but fails after merging.
4. Setup time per worktree on native Windows.

## Sources

| ID | Source and link | Date or version | How read (raw text / summary) | Type |
|---|---|---|---|---|
| S1 | Li et al., [When Sub-Agents Work in Parallel](https://arxiv.org/html/2610.10263) | 2026-10-07; GPT-5.4, Opus 5, Kimi K3 | Raw text | Paper, university authors |
| S2 | Lyu, Yin, Zhang, [When Are Parallel Subagents Effective for Coding?](https://arxiv.org/html/2611.33893) | 2026-11-25; GPT-5.6 to 6.1 Sol, Opus 5.5 | Raw text, main parts | Paper, university authors |
| S3 | Vals AI, [Multi-agent Vibe Code Bench](https://www.vals.ai/research/multi-agent-vibe-code-bench) | Read 2026-12-22 | Raw text, main parts | Benchmark company report |
| S4 | Vals AI, [Swarm Speed](https://www.vals.ai/benchmarks/swarm_speed) | 2026-11-23 | Raw text | Benchmark company report |
| S5 | Yang et al., [When Parallelism Pays Off](https://arxiv.org/html/2606.00953) | 2026-05-31; GPT-5-mini | Raw text | Paper, authors' own tool |
| S6 | Geng, Neubig, [Effective Strategies for Asynchronous Software Engineering Agents](https://arxiv.org/html/2603.21489) | v2, 2026-07-08; Sonnet 4.5, MiniMax 2.5, GLM 4.7 | Raw text | Paper, authors' own tool |
| S7 | Luyten et al., [What Do Additional Agents Buy?](https://arxiv.org/html/2612.28759) | 2026-12-17; includes Sonnet 5, Gemini 3.8 Flash | Raw text, software parts | Paper |
| S8 | Kim et al., [Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296) | First version 2025-12-09; older models | Raw text, software parts | Paper |
| S9 | OpenAI, [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) | Read 2026-12-22 | Raw text, relevant parts | Official documentation |
| S10 | Khatua et al., [CooperBench](https://arxiv.org/html/2601.13295) | January 2026; GPT-5, Sonnet 4.5 and others | Raw text, main parts | Paper |
| S11 | Replit, [Throwing Headcount at the Problem](https://frontier.replit.com/throwing-headcount-at-the-problem/) | 2026-11-19 | Raw text, main parts | Vendor study |
| S12 | Anthropic, [Agent teams](https://code.claude.com/docs/en/agent-teams.md) | Read 2026-12-22 | Raw text, relevant parts | Official documentation |
| S13 | Anthropic, [Run agents in parallel](https://code.claude.com/docs/en/agents.md) | Read 2026-12-22 | Raw text, relevant parts | Official documentation |
| S14 | Anthropic, [Worktrees](https://code.claude.com/docs/en/worktrees.md) | Read 2026-12-22 | Raw text, relevant parts | Official documentation |
| S15 | Xu, Subramanian, Karthik, [AI Agent Pull Requests on GitHub](https://arxiv.org/html/2607.04697) | 2026-07-06 | Raw text, main parts | Paper |
| S16 | Xia, Wu, Park, [Passes Alone, Fails Together](https://arxiv.org/html/2609.25396) | 2026-09-21; includes GPT-5.5 | Raw text | Workshop paper |
| S17 | GitHub, [Managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) | Read 2026-12-22 | Raw text, relevant parts | Official documentation |
| S18 | [LoopsBench](https://arxiv.org/html/2608.00267), Tables 3, 6 and 7 | 2026-08 | Raw text, relevant parts; ratios are my calculation | Paper |
| S19 | Jellyfish, [Botsitting doesn't scale](https://jellyfishresearch.substack.com/p/botsitting-doesnt-scale) | October 2026 data | Raw text, relevant parts | Vendor data |
| S20 | METR, [Time savings from coding agent transcripts](https://metr.org/notes/2026-02-17-exploratory-transcript-analysis-for-estimating-time-savings-from-coding-agents/) | 2026-02-17 | Raw text, relevant parts | Exploratory research note |

## Not verified

- **Refused by the fetch policy, not read:** `anthropic.com/engineering/effective-harnesses-for-long-running-agents`, `claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them` and `claude.com/resources/articles/multi-agent-coordination-patterns`.
- **Found, not opened:** a [test of one feature with 1, 4 and 8 agents](https://bernstein.readthedocs.io/en/latest/blog/ten-agents-one-release/), published by a tool's own project.
- **Read but not used as evidence:** the [Codacy overview](https://blog.codacy.com/are-agent-swarms-worth-it), a secondary source that led to S1 and S11.
