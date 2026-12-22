# When should an agent's context end, and what does a restart cost compared with compaction or carrying on?

Researched: 2026-12-22

## Short answer

End a context at a finished, verified unit of work, once the state that matters is on disk. Use a token limit only as a safety net. Confidence is moderate: several benchmarks point this way, but no study found compares all three options (carry on, compact, restart from files) on long changes to an existing code base. Quality can fall as context grows, but the size of the fall depends strongly on model and task. No evidence supports a fixed token number for a coordinator, worker or reviewer. With today's cache prices, a restart pays for itself after about 14 further requests in our example, and at once if the cache has expired and the note already exists. The main risk of both compaction and restart is losing rules and decisions that were never written down.

Terms: **compaction** replaces old conversation with a summary. **Restart** opens an empty context that reads files and a handoff note. **Prompt cache** stores an already processed prompt start, so re-reading it is cheap.

## Findings

### 1. Benchmarks show a fall with length, but not one common curve (moderate)

- LOCA-bench keeps 15 tasks fixed and grows the data around them. Claude Opus 4.5 falls from 96% at 8K tokens to 34% at 128K and 14.7% at 256K; GPT-5.2 falls from 72% to 21.3% [S1]. These are office-style tool tasks on older models. The number is the size of the environment, not the live context.
- "No Reset" runs SWE-Bench Pro tasks one after another in one session. With a 200K window, Opus 4.6 and GPT-5.4 stay within 0.8 points of separate runs. When up to 900K tokens of raw history are kept, they score 7.1 and 4.3 points below that baseline [S2]. Its tasks do not depend on each other.
- A small vendor test (three synthetic sessions per length, five models) found single facts recalled perfectly to about 900K tokens. Counting events across the session fell from 67% correct at about 20K to 40% at about 80K [S3].
- Anthropic says accuracy and recall degrade as tokens grow [S4], as a gradient, not a cliff [S5]. (vendor claim)

### 2. Evidence from real coding sessions is thin (no good evidence found on quality)

- No study found measures success against context size in real sessions.
- Microsoft analysed 13.5M GitHub Copilot sessions. Only 7.8% compacted, but these used 44.2% of all tokens. This measures cost and delay, not quality [S6].
- In SWE-bench runs, failed attempts tend to be longer [S7]. The authors say they cannot tell whether length causes failure or hard tasks cause length. A larger study compared runs of the same task and model: failed runs were not longer [S8].

### 3. Compaction keeps the task but loses rules and decisions (moderate to strong)

- Across three long benchmarks, moving the compaction point between 160K and 380K made no measurable difference for Opus 4.6 and GPT-5.4. GPT-5.3-Codex did worse at low thresholds on one benchmark. Few tasks, two runs per setting [S9].
- In 44 real sessions from the same study, summaries dropped 6.2% of feature requirements, but 35.9% of process instructions and 36.8% of "do not touch" limits [S9]. In a controlled suite, compactors kept only 17% of added side constraints on average [S10].
- With summaries forced to 10% of the original length, tasks that had been solved three times out of three succeeded only 56.7% of the time on average, and 68.5% with the best summariser [S11]. The coding histories were short.
- Summaries can also turn an open question into a false conclusion. In one repeated case, the agent kept its chosen direction in 13 of 35 runs after default compaction, and in 15 of 15 without compaction [S12]. One case, one local model, authors' own tool.

### 4. Restart from files works, if the note carries what the code cannot (moderate)

- ChainSWE is the closest test of "fresh conversation, same repository" against "keep the conversation". Over seven models and chains of dependent bug fixes, results were equal: 36.5% per bug fresh, 36.9% with history. Keeping history often cost slightly more. GPT-5.5 was an exception and gained from history in two of three setups [S13].
- In the same study both options were far below runs given correct earlier code (58.9%) [S13]. **Errors left in the repository hurt much more than the choice of context.**
- "Handoff Debt" stopped agents mid-task and gave successors different information. Compared with the repository alone, notes cut total prompt tokens by 42 to 63% and median agent steps by 20 to 46%. Gains in solved tasks were smaller, and significant for only one of three models. The benefit was largest after a failed test [S14]. Models: open-weight, 24B to 31B.
- "Handoff Tax" keeps the repository and changes the model mid-task. When a stronger model took over, dropping the history beat a summary (GPT pair: 79.7% against 68.8%). When a weaker model took over, dropping it was worse (Claude pair: 60.9% against 66.8% with a summary) [S15]. This suggests that a fresh start helps when the earlier path was poor, and hurts when it held good reasoning.
- Anthropic reports that resets were essential in its harness for Sonnet 4.5. With Opus 4.5 it dropped them and used one session with automatic compaction [S16]. (vendor claim, building new apps)

### 5. A unit boundary is better supported than a token threshold, but indirectly (weak to moderate)

- SelfCompact lets the model compact when a sub-task is resolved, and holds back in the middle of reasoning. It usually matched or beat a fixed threshold at lower cost, on mathematics and web search, not coding [S17].
- AutoCompact trained a 30B coding model to choose the moment. Pass rate rose 9.2 points on SWE-bench Verified, even where the window never filled [S18]. Training and timing are mixed in this result.
- Switch-SWE mixed unfinished tasks in one conversation. Success on the main task fell by 11.5 points on average over seven agents [S19]. This supports finishing a unit before switching.
- Claude Code's documentation advises compacting at a natural break and clearing between unrelated tasks [S20][S21]. (vendor advice)
- Against small units: splitting the prompt of one task into steps about doubled cost, with no stable change in success [S22].

### 6. No absolute threshold per role is supported (no good evidence found)

- **Worker:** the evidence conflicts. S9 finds no effect between 160K and 380K for two models. In CompactionBench (400K window, GPT-5.6 Sol), compacting at 50% beat compacting at 90%: 73.0% against 69.3%, and $18.54 against $21.93 [S6]. With GPT-5.4, a background version at 50% scored below the 90% setting (52.6% against 56.7%) [S6].
- **Reviewer:** in SWE-PRBench, eight models found fewer issues when given more surrounding material. But the prompts were only 2,000 and 2,500 tokens, and the author says length alone cannot explain it [S23].
- **Coordinator:** no controlled study found.
- Claude Code compacts current 1M-window models near 400K by default (in practice about 367K). The documentation calls this tuned for "best cost and performance", but the pages read give no data [S24].

### 7. Cache rules decide the cost (strong for prices; the example is our calculation)

Prices for Claude Opus 5.6 per million tokens: input $4, 5-minute cache write $5, 1-hour cache write $8, cache read $0.20, output $20 [S25]. Cache reads cost 0.05 times input, against 0.1 on Opus 5. There is no long-context surcharge on this model [S25]. Each use renews the cache lifetime [S26].

In Claude Code, the main conversation gets one hour on a subscription within plan limits, and five minutes on an API key or usage credits. Subagents get five minutes by default [S20].

**Example.** A context holds 300K tokens. The next unit needs 60 requests, each adding 1.5K tokens. The work's own output and new cache writes are the same in all cases, so they are left out. Five-minute cache.

Assumptions:

- Compaction: a 6K summary, 20K rewritten to cache, next context starts at 40K.
- Restart: a 3K note written by the old context, 60K loaded, and 15 extra requests to find its way (40K context and 300 output tokens each).
- Cold restart: the note was written before the break.

| Option | Cache warm | Cache expired |
|---|---:|---:|
| Carry on | $4.13 | $5.57 |
| Compact | $1.29 | $2.43 |
| Restart from files | $1.88 | $1.76 |

- **Break-even with a warm cache:** compaction after about 6 requests, restart after about 14. For a short remainder, carrying on is cheapest.
- **After expiry:** carrying on rewrites 300K tokens ($1.50, or $2.40 with the 1-hour price). Compaction must also reprocess the old history as uncached input [S20]. Restart does not.
- **Sensitivity:** the result depends on orientation cost. A missing note can more than double prompt tokens [S14].
- **Measured support:** in Copilot sessions, the median cache hit rate fell from 99% before compaction to 27% after. Compaction took a median 22% of the turn's time [S6].
- **Limit:** these are API prices. They do not show how a subscription counts usage.

## What this means for choosing a run shape

All points here are inference from the findings.

1. **Default:** one context per coherent, verifiable unit. End it after checks pass, the work is saved, and the note is written.
2. **Verify before the boundary.** A clean context on top of wrong code is still a bad start.
3. **Carry on** when the next unit uses the same files and reasoning, the remainder is short, and the cache is warm.
4. **Compact** in the middle of a unit, when live reasoning matters and a clean stop is not possible.
5. **Restart** when the unit is done, the topic changes, the path was wrong, or a long pause is coming. Write the note before the pause.
6. **Put rules in files that are reloaded.** The note should hold decisions and reasons, rejected options, failed checks, open questions, limits and the next step. Mark open questions as open.
7. **Treat token limits as a configurable alarm,** not as a proven quality limit, for any role.
8. **Give a reviewer a focused context,** not a special token limit.

## Disagreements and limits

- Raw history beat summaries in ChainSWE [S13], while early compaction beat late compaction in one CompactionBench test [S6].
- An older study found that hiding old tool output matched summaries at similar or lower cost [S27]. So there are more options than these three.
- Most tests use public Python issues, fixed goals and no user. Real plans contain more unwritten rules, so benchmarks may understate the loss [S9].
- Many sources are recent preprints. Several authors test their own method [S6][S12][S17][S18].
- Few results cover the newest models.

## To test ourselves

1. On one real multi-unit plan, compare carry on, compact at the boundary, and restart from a note. Measure passed checks, broken rules, cost and time, with at least three runs each.
2. How many requests and tokens does a fresh worker use before its first useful edit?
3. Which planted rules and decisions survive compaction, and which survive our handoff note?
4. How often do pauses exceed the cache lifetime in normal work?

## Sources

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [LOCA-bench](https://arxiv.org/abs/2602.07962) | Feb 2026 | Raw text, parts | Preprint, own benchmark |
| S2 | [No Reset](https://arxiv.org/abs/2611.41417) | Nov 2026 | Raw text, parts | Preprint, Meta contact author; also proposes a training method |
| S3 | [OpenRouter, Context Rot](https://openrouter.ai/blog/tutorials/context-rot/) | 1 Dec 2026 | Raw text, parts | Vendor test |
| S4 | [Claude docs, Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows) | Read 2026-12-22 | Raw text | Official docs |
| S5 | [Anthropic, Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | 29 Sep 2025 | Raw text, parts | Vendor post |
| S6 | [CompactionBench](https://www.microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench/) | Nov 2026 | Raw PDF text, main body | Microsoft and UIUC preprint, own method |
| S7 | [Limits of Long-Context Reasoning in Bug Fixing](https://arxiv.org/abs/2602.16069) | Feb 2026 | Raw text, parts | Preprint, older and small models |
| S8 | [How Do AI Agents Spend Your Money?](https://arxiv.org/abs/2604.22750) | Apr 2026 | Raw text, parts | Preprint |
| S9 | [Benchmarks Are Surprisingly Compaction-Friendly](https://arxiv.org/abs/2610.31778) | v2, Nov 2026 | Raw text, main body | Preprint |
| S10 | [Lost in Context Compaction](https://arxiv.org/abs/2608.11242) | Jul 2026 | Raw text, parts | Preprint, own fix |
| S11 | [CompAct-Bench](https://arxiv.org/abs/2611.25673) | Nov 2026 | Raw text, parts | Preprint, own benchmark |
| S12 | [Wait... what was I doing?](https://arxiv.org/abs/2611.38421) | Nov 2026 | Raw text, parts | Preprint, own tool |
| S13 | [ChainSWE](https://arxiv.org/abs/2607.02606) | Jul 2026 | Raw text, parts | Preprint, own benchmark |
| S14 | [Handoff Debt](https://arxiv.org/abs/2606.02875) | v2, Aug 2026 | Raw text, main body | Preprint |
| S15 | [The Handoff Tax](https://arxiv.org/abs/2608.24358) | Aug 2026 | Raw text, parts | Preprint |
| S16 | [Anthropic, Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) | 24 Mar 2026 | Raw text, parts | Vendor post |
| S17 | [Self-Compacting Language Model Agents](https://arxiv.org/abs/2606.23525) | Jun 2026 | Raw text, parts | Preprint, own method |
| S18 | [AutoCompact](https://arxiv.org/abs/2610.02163) | Oct 2026 | Raw text, parts | Preprint, own method |
| S19 | [Switch-SWE](https://arxiv.org/abs/2611.02017) | Nov 2026 | Raw text, parts | Preprint, own benchmark |
| S20 | [Claude Code docs, Prompt caching](https://code.claude.com/docs/en/prompt-caching) | Read 2026-12-22 | Raw text, parts | Official docs |
| S21 | [Claude Code docs, Best practices](https://code.claude.com/docs/en/best-practices) | Read 2026-12-22 | Raw text, parts | Official docs |
| S22 | [SWE-TaskFlow](https://arxiv.org/abs/2610.09633) | Oct 2026 | Raw text, parts | JetBrains preprint |
| S23 | [SWE-PRBench](https://arxiv.org/abs/2603.26130v1) | v1, Mar 2026 | Raw text, parts | Preprint, own benchmark |
| S24 | [Claude Code docs, Model configuration](https://code.claude.com/docs/en/model-config) | Read 2026-12-22 | Raw text, parts | Official docs |
| S25 | [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Read 2026-12-22 | Raw text, parts | Official docs |
| S26 | [Claude docs, Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) | Read 2026-12-22 | Raw text, parts | Official docs |
| S27 | [The Complexity Trap](https://arxiv.org/abs/2508.21433) | v3, 2025 | Raw text, parts | JetBrains preprint, older models |

## Not verified

- **Unreadable, refused by the fetch policy:** [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents). Not used as a source.
- **Found, not opened:** OrchBench (arXiv 2607.25656, a simulation that varies context limits per agent); Beyond Compaction (arXiv 2606.11213); Bud ContextCompact 2.0 (arXiv 2610.25516); ContinuityBench (cited in S19).
- **Secondary claim only:** reports that Amp replaced compaction with handoffs. No primary source was read.
- **Lead not used:** arXiv 2612.15434. Only its abstract was read. It warns that token counts without cache accounting can reverse a cost comparison.
