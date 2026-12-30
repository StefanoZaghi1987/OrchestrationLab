# Roadmap

The research and the first version of the method are written. The method has been used on one real job, and no trial has compared ways of working yet. This page lists what comes next, what must still be proved, and what will not be built now.

## Next steps

1. **Done: a first real job with the tools of today,** attended, with four units in one session. It used the pages and the templates. Its problems are corrected in the method, the templates and the specification. One job proves nothing about time or tokens.
2. **The skill `plan-run`,** built from its [specification](specs/plan-run.md) and released as version 2.0.0. It prepares the choice before a run, presents the results after it, and contains the scripts for the run. Missing: the first use of both modes on a real plan, and trials of the released text. Not all cases ran on it, and none in WSL ([limits](../trials/plan-run/results.md#limits)).
3. **The link from ClaudeHarness.** Its documentation does not name this project yet. The link is added when the skill can be imported there.
4. **Two to four more real jobs,** with the decision rule written first ([how to measure](method/measuring.md)). So few jobs can show only large differences. A real comparison of two ways of working needs the 6 to 10 jobs of that page.
5. **A first real night in the container.** [`run_isolated.py`](harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy) gives the boundary, and it was tried with failures caused on purpose, without a real model. Missing: a short attended run with a real login, then one night on work that can be thrown away.
6. **A second module:** the review of specifications and plans. A first version is [plan readiness](method/plan-readiness.md).

```mermaid
flowchart LR
    S1["1 First real job<br/>done"] --> S2["2 Skill<br/>released, waits for<br/>a real plan"]
    S2 --> S3["3 Link<br/>use it from<br/>ClaudeHarness"]
    S3 --> S4["4 More jobs<br/>first measures of<br/>time and tokens"]
    S4 --> S5["5 First night<br/>leave a run alone<br/>safely"]
    S5 --> S6["6 Review module<br/>shorter preparation<br/>of plans"]
```

The order is a judgement, and the real jobs can change it. Step 5 does not depend on steps 2 to 4: it moves forward when unattended work is needed.

If the trials show that only one small skill is worth keeping, the project moves into ClaudeHarness ([ADR-001](decisions/ADR-001-separate-repository.md)).

## Hypotheses to test

These ideas are plausible, not proved. No page of the method may present them as facts.

| Hypothesis | What would support it |
|---|---|
| A chain driven by a script gives the same quality as nested coordinators, with fewer failures | Similar jobs run both ways: verified units, repairs, lost reports |
| A goal condition on a coordinator prevents early stops, without more cost | Runs that stopped before the list was finished, and cost, with and without the condition |
| Nested coordinators save tokens on very long plans | Cost of the whole tree of agents per verified unit, next to one coordinator that is replaced after some units |
| A coordinator is worth its cost only when decisions between units are frequent | Number of decisions per run, next to cost and human time |
| One worker can build a small group of similar units better than one worker for each | Cost and repairs per verified unit |
| In a second review, reading only the changes is enough | Errors found later in parts that did not change |
| Fewer units, matched to what a person can review, finish sooner | Time from start to **reviewed**, not to written |
| A reviewer from another model family finds more real errors | Proven findings and false alarms on the same changes |
| An automatic restart at a context limit is better than ending at a unit | Lost decisions, repairs, cost |
| Failures caused on purpose before a run prevent failures during it | Runs that stopped without a usable state |

## Tool ideas

A tool is built only when real use shows the problem that it solves. Four tools came before the trials: [`run_units.py`](harnesses/claude-code.md#a-chain-of-sessions-with-run_unitspy), because a chain without a person cannot exist without it, [the context alarm](harnesses/claude-code.md#the-context-alarm), because no built-in function warns the agent, [`run_isolated.py`](harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy), because work without a person needs a boundary, and [the compaction defence](harnesses/claude-code.md#the-compaction-defence), because a summary loses the written rules. They are small, and the trials decide if they stay.

These are still ideas:

- a check that a project is ready for a run: tests, permissions, isolation;
- a script check of a plan: IDs, dependencies, missing checks, shared files;
- a morning report built from Git, exit codes and logs;
- a time limit for each session of `run_units.py`, so that one session that hangs does not use the whole night;
- a warning when a harness page or a research note is old;
- a probe of the `data` field of a message, for a later release;
- a trial of the defence on a Team or Enterprise login, with the check of the first message of an interactive session.

## Not now

| Not built | Reason |
|---|---|
| A score that chooses the run shape | The evidence does not support numbers |
| Data files and schemas for methods and claims | Pages and research notes are enough for the present size |
| Graphical interface, database, hosted service | Outside the aim of the [vision](vision.md) |
| Pages for many harnesses | Each one needs regular checks. Contributions are welcome |
| A driver with parallel writers, its own database or automatic repair | `run_units.py` stops at the first problem on purpose. More would need proof from real use |
| Our own task tracker or scheduler | Existing tools cover it, and `run_units.py` can read one of them: see [external tools](research/external-tools.md) |
