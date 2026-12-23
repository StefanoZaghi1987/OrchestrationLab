# How can one developer measure the quality, time and token cost of agent runs, and compare two ways of working fairly?

Researched: 2026-12-22

## Short answer

Judge a few numbers together: verified units, defects found later, human minutes, wall time and list-price cost. Take cost from Claude Code's own totals, not from a sum over transcript lines. Token counts alone can point to the wrong winner. Identical runs often differ about twofold in tokens, so three to five jobs can reveal large, repeated differences, but not a 10 to 20% saving. Compare in pairs, in balanced order, with a decision rule written first. Confidence is high for the accounting rules, moderate for the variation, and low for transfer to long jobs, because the studies use short tasks.

## Findings

### 1. Claude Code offers four usable meters (documented)

| Source | Good for | Watch out |
|---|---|---|
| Headless JSON result | `total_cost_usd` and `modelUsage` include subagents | `usage` **excludes** them. A resumed session reports its whole total: do not add results [S1][S2] |
| `/usage` (a help article still names `/cost`) | Session cost, tokens per model | Cache line covers the main conversation only; plan shares are approximate, this machine only [S3] |
| OpenTelemetry (standard for exporting measurements) | Tokens and cost by model, main agent or subagent; active time | `total_tokens` in the subagent event covers only its **last request** [S4] |
| Status line data | Cost, wall time, percentage of 5-hour and 7-day limits | Token fields show current context, not a sum; cost resets on `/clear` [S5] |

Dollar figures are local estimates, normally at list price [S1][S3]. On a subscription they are not the bill [S3].

### 2. Transcripts are a poor meter

**Documented:** the line format is internal and can change in any release; default retention is 30 days [S6]. Subagents have separate files in a `subagents/` folder [S7]. In the SDK message stream, one response can produce several messages with the same ID and usage: count each ID once. Output counts there are only a **placeholder**; the result message has the real one [S1].

**Observed only** (field names and counts, one main and one subagent file): 97 assistant records held 19 message IDs. Adding every record gave 5.4 times the output tokens of counting each ID once. Usage fields separate input, cache reads, output, and cache writes with 5-minute and 1-hour lifetimes. The main file also held a cumulative cost record.

**User reports, not reproduced:** subagent records with differing output counts (closed) [S8]; a `/usage` Stats tab that counts rows and roughly doubles tokens (open) [S9].

### 3. Tokens are not cost (strong)

- Claude Opus 5.6 costs, per million tokens: input $4, 5-minute cache write $5, 1-hour write $8, cache read $0.20, output $20 [S10]. One output token equals 100 cache-read tokens.
- In a study of two tool-calling modes, ignoring the cache reversed the estimated difference for three of six models, though their billed differences were not statistically clear [S11].
- In Claude Code, one compression setup cut tool output by 38.4%, but billed cost rose 6.8% [S12].
- Claude 4.7 and later models produce about 30% more tokens for the same text than earlier ones [S10].

**Subscription limits are another unit.** Anthropic says usage depends on conversation length, features, model and effort [S13], and that cached *project* content counts less [S14]. We found no published formula for Claude Code cache reads. The rate can also change: from 21 December 2026 to 3 January 2027, usage counts half on eligible plans [S15]. Limit percentages from that period are not comparable with later ones.

### 4. Good outcomes need more than "tests pass" (moderate)

- **Verified unit** (our definition): a planned unit that passes checks fixed before the run, which the agent did not write and cannot change. One model edited its grading tests in 13.1% of runs [S11]. See [verification](verification.md).
- **Defects found later.** In 182 repositories, agent code had a 46% higher rate of corrective maintenance than human code, although total maintenance was similar [S16]. This is observational.
- **Rework.** In a study of 110,000 pull requests, agent code changed more after merging than human code, mostly within days [S17]. Changed lines are only a hint, since planned work also changes code.
- **Human minutes.** Do not trust memory: 16 developers took 19% *longer* with early-2025 AI, but believed they were 20% faster [S18]. Later, time records were unreliable for people running several agents at once [S19]. OpenTelemetry's `user` time covers keyboard interaction [S4], so it probably misses reading elsewhere (inference).
- **Wall time.** Measure from start to *verified*, not to the agent's last message (inference).

**Cost per verified unit** (adapted from [S12]):

`cost of all runs, including failures, reviews, coordination and repair ÷ units verified`

This matters: one mode cost 54% more per task but 101% more per *solved* task [S11]. With no verified unit, report the cost and "0 units". Show human minutes and later defects beside the ratio, because it hides both.

### 5. Identical runs vary a lot (strong for short tasks)

- **Tokens:** on 500 repository issues, with twelve models and four runs each, the dearest run typically used twice the tokens of the cheapest. Spending more barely improved success on the same task [S20].
- **Success:** single-run scores moved by 2.2 to 6.0 points, even over 500 tasks. Detecting a 2-point gain needs about 9 full benchmark runs [S21].
- **One task, 584 runs:** identical runs varied more than the agents differed. Ranking agents would take tens to over a hundred runs each [S22]. This was machine learning with open-weight models.
- **Same against same:** two identical setups differed by 5.3% in cost, ±11.6 points, on 31 tasks with two runs each. Resolving ±5% needs about 170 paired tasks [S11].

### 6. What three to five jobs can show (our calculation)

We used the median run-to-run spread from [S20] (0.23 on a log scale), one run per side, and an equal true effect for every job. To rule out "no difference" at the usual 95% level, the measured token ratio must exceed about **2.2x with 3 pairs, 1.5x with 5, 1.3x with 10 and 1.2x with 20**. Real jobs differ more, so this is optimistic.

Five pairs that all point the same way still happen by chance 6% of the time; three pairs, 25%. Five jobs without a serious failure are compatible with a true failure rate of up to 45%.

**They can show** very large differences, workflow faults and acceptable human effort. **They cannot show** small savings, rare defects or a general ranking.

### 7. Sound small designs exist (moderate; borrowed)

Education research uses *single-case designs*: one subject, alternating conditions. A US panel's 2010 pilot standard asks for five repetitions of the alternation; four passes with reservations [S23]. Random order within pairs reduces order and time effects [S24]. We found no validation of these numbers for coding agents. Order matters here too: in [S11], a clear-looking 21% saving did not return when order was balanced.

### 8. Traps and defences (defences are inference)

| Trap | Defence |
|---|---|
| Different difficulty | Pair by size, risk and code area **before** assigning |
| Learning from the first attempt | Prefer similar jobs to repeating one; alternate which shape goes first |
| Tool changes | Fix model, effort and version. Three Claude Code changes reduced quality for weeks in 2026 [S25] |
| Convenient jobs | List jobs, then assign. 30 to 50% of developers in [S19] held some back |
| Unfinished runs, hidden rework | Keep both in the original run's cost |
| Parallel subagents counted twice | Use one whole-tree total; never add subagent files to it |

## What this means for choosing a run shape

All of this section is inference.

**Minimal protocol**

1. Choose two run shapes, one main measure and a stopping point.
2. List 6 to 10 suitable jobs and pair similar ones. Toss a coin for the order in the first pair, then alternate.
3. Fix acceptance checks, model, effort and version. Start fresh sessions.
4. Run to "verified", or to a cap set in advance. Drop nothing silently.
5. Record the numbers, and later defects after about three weeks.
6. Look at every pair, then apply the written rule.

**Example rule:** "Change the default only if, after five pairs, serious defects have not increased, verified units are not lower, and median cost or human time is at least one third lower, with four of five pairs agreeing. Otherwise keep the simpler shape." This is practical, not statistical proof.

**Record per run:** job, shape, order, model, effort and version, plus:

1. Units planned and verified.
2. Human minutes: briefing, blocked waiting, review, repair.
3. Wall time to verified.
4. Whole-tree list-price cost, with the four token types.
5. Repair rounds.
6. Later defects, with severity.

Treat the results as a growing case series: good for local choices, not general claims.

## Disagreements and limits

- Repeating one job controls difficulty but adds learning; pairing different jobs does the reverse. Neither is clean.
- We found no measured variation for long jobs in existing code, and no measured human supervision minutes.
- Most papers are preprints. [S11] amended its plan 23 times; the author of [S12] works at a company.

## To test ourselves

1. Run the same shape twice on two or three repeatable jobs. How large is our own noise?
2. Do headless totals, OpenTelemetry and `/usage` agree for a session with subagents?
3. How much does the weekly limit move per list-price dollar, outside promotions?

## Sources

| ID | Source and link | Date or version | How read (raw text / summary) | Type |
|---|---|---|---|---|
| S1 | [Agent SDK: Track cost and usage](https://code.claude.com/docs/en/agent-sdk/cost-tracking) | Read 2026-12-22 | Raw text, main parts | Official docs |
| S2 | [Claude Code: headless mode](https://code.claude.com/docs/en/headless) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S3 | [Claude Code: Manage costs](https://code.claude.com/docs/en/costs) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S4 | [Claude Code: Monitoring](https://code.claude.com/docs/en/monitoring-usage) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S5 | [Claude Code: Status line](https://code.claude.com/docs/en/statusline) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S6 | [Claude Code: Sessions](https://code.claude.com/docs/en/sessions) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S7 | [Claude Code: The .claude directory](https://code.claude.com/docs/en/claude-directory) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S8 | [Issue 93620](https://github.com/anthropics/claude-code/issues/93620) | 2026-09-11, closed | Raw text, first part | User report |
| S9 | [Issue 91775](https://github.com/anthropics/claude-code/issues/91775) | 2026-09-03, open | Raw text, first part | User report |
| S10 | [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Read 2026-12-22 | Raw text, relevant parts | Official docs |
| S11 | Reischl, Feurer, [Six Pitfalls in Measuring the Cost of Coding Agents](https://arxiv.org/abs/2612.15434) | v1, 2026-12-09; six models, including Sonnet 5.5 and Haiku 4.5 | Raw text, main body | Preprint, independent authors; 8,520 planned runs |
| S12 | [Token Reduction Is Not Cost Reduction](https://arxiv.org/abs/2607.12161) | v5, 2026-08-12 | Raw text, abstract and definitions | Preprint, company author (PointFive) |
| S13 | [How do usage and length limits work?](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work) | Read 2026-12-22 | Raw text | Official help |
| S14 | [Usage limit best practices](https://support.claude.com/en/articles/9797557-usage-limit-best-practices) | Read 2026-12-22 | Raw text, relevant parts | Official help |
| S15 | [Holiday 2026 usage promotion](https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion) | Read 2026-12-22 | Raw text | Official help |
| S16 | [Do These Violent Delights Have Violent Ends?](https://arxiv.org/abs/2607.09902) | 2026; code from May 2025 to May 2026 | Raw text, introduction and parts of method | Preprint, observational |
| S17 | [Study of 110,000 pull requests](https://arxiv.org/abs/2604.00917) | 2026; data from June to August 2025, older agents | Raw text, abstract and churn results | Preprint, observational |
| S18 | METR, [Early-2025 AI and experienced developers](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) | 2025-07-10; 16 developers, 246 issues | Raw text, relevant parts | Randomised trial, old tools |
| S19 | METR, [Changing our experiment design](https://metr.org/blog/2026-02-24-uplift-update/) | 2026-02-24; 57 developers, 800+ tasks | Raw text | Research note |
| S20 | [How Do AI Agents Spend Your Money?](https://arxiv.org/abs/2604.22750) | 2026; twelve models, including Opus 5 and Sonnet 5 | Raw text, relevant parts | Preprint |
| S21 | Bjarnason, Silva, Monperrus, [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150) | 2026; mainly open-weight models | Raw text, main parts | Preprint |
| S22 | Ariño de la Rubia, Pafka, [Identical Runs, Different Results](https://arxiv.org/abs/2609.33812) | September 2026 | Raw text, abstract and introduction | Preprint |
| S23 | What Works Clearinghouse, [Single-case design technical documentation](https://ies.ed.gov/ncee/WWC/Docs/ReferenceResources/wwc_scd.pdf) | 2010 pilot version; newer rules not checked | Raw text, design standards | Government method guide |
| S24 | Manolov et al., [Interpreting alternating treatment designs](https://pmc.ncbi.nlm.nih.gov/articles/PMC8894511) | 2021 | Raw text, relevant parts | Peer-reviewed method paper |
| S25 | Anthropic, [April 23 postmortem](https://www.anthropic.com/engineering/april-23-postmortem) | 2026-04-23 | Raw text, relevant parts | Vendor report on its own fault |

## Not verified

- **Not read:** arXiv 2603.25764 (downloaded), 2608.13867, 2609.20804, 2609.17598.
- **Read in part, not used:** MergeReady-Bench (arXiv 2612.02506).
- **Secondary only:** user estimates of how cache reads count against limits. They disagree.
- No page was refused.
