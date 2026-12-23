# Measuring

Measure to answer one question: *does this way of working give more verified work for the same time and cost?* A few numbers for each run are enough.

## The unit of measure

**Cost per verified unit** = cost of everything, divided by the number of verified units. "Everything" includes failed runs, reviews, coordination and repairs. If no unit was verified, report the cost and "0 units".

One number hides too much, so look at it together with later defects and human time.

## What to record

Six numbers for each run, in the [debrief](../templates/debrief.md):

1. Units planned and units verified.
2. Human minutes: preparation, waiting for you, review, repair.
3. Wall time from the start to **verified**, not to the last message of the agent.
4. Cost at list price for the whole tree of agents, with the types of token: input, cache write, cache read, output.
5. Repair rounds.
6. Defects found later, with their severity. Look again after about three weeks.

Also write down the **longest unit** (minutes and cost) and the **largest context**. The next preflight uses them: the first for [the limits of a script](choosing.md#limits-for-a-script), the second to see if the work fits in one context.

Add the job, the run shape, the order, the model, the effort and the version of the harness.

## Traps in counting

- **Tokens are not cost.** Reading from the cache is many times cheaper than output. A comparison that ignores the cache can name the wrong winner.
- **Count the whole tree once.** Some totals leave out subagents, others already include them.
- **Prefer the totals of the harness** to your own sum over its log files. In one log, adding every line gave more than five times the real output, because one answer covers several lines.
- **A subscription limit is another unit.** It depends on rules that are not published and can change. Parallel work reaches it sooner, even when the total is the same.
- **Do not trust memory for time.** In one study, developers believed that they were faster when they were slower. Write the minutes down.

Where Claude Code gives each number: [its page](../harnesses/claude-code.md#measuring).

## Compare two ways of working

Two identical runs can differ by a factor of two in tokens. So one run proves nothing, and a few runs show only large effects.

| Pairs of jobs | Difference in tokens needed to see an effect |
|---|---|
| 3 | about 2.2 times |
| 5 | about 1.5 times |
| 10 | about 1.3 times |
| 20 | about 1.2 times |

These values are our own optimistic calculation. Real jobs differ more.

1. Choose two ways of working, **one** main measure and the end of the trial.
2. List 6 to 10 real jobs and form pairs of similar size, risk and code area. Do this **before** you assign them.
3. Alternate which way goes first.
4. Fix the acceptance checks, model, effort and version.
5. Run each job to "verified" or to a limit set before. Drop nothing without saying it.
6. **Write the decision rule before the first run,** then apply it.

Example of a rule:

> Change the default only if, after five pairs, serious defects have not increased, verified units are not fewer, and the median cost or human time is at least one third lower, with four of five pairs in agreement. Otherwise keep the simpler way.

This is a practical rule, not statistical proof. Publish failures too.

## The limit that matters

A run can produce more than a person can review. Then unverified work grows, not finished work. If your review time is the bottleneck, more agents will not help: choose fewer units, clearer reports and better automatic checks.

## Evidence

[Measuring runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/measuring-runs.md). No measure was found of the human minutes needed to supervise agents, or of the variation of long jobs in existing code.
