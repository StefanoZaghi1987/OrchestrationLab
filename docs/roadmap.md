# Roadmap

The research and the first version of the method are written. The method has not been tested on real work. This page lists what comes next, what must still be proved, and what will not be built now.

## Next steps

1. **The skill `plan-run`,** built from its approved [specification](specs/plan-run.md). It prepares the choice before a run and presents the results after it.
2. **The link from ClaudeHarness.** Its documentation does not name this project yet. The link is added when the skill can be imported there.
3. **Trials on three to five real jobs,** with one attended use of `run_units.py` among them, and with the decision rule written first ([how to measure](method/measuring.md)). So few jobs can show only large differences.
4. **A second module:** the review of specifications and plans. A first version is [plan readiness](method/plan-readiness.md).

If the trials show that only one small skill is worth keeping, the project moves into ClaudeHarness ([ADR-001](decisions/ADR-001-separate-repository.md)).

## Hypotheses to test

These ideas are plausible, not proved. No page of the method may present them as facts.

| Hypothesis | What would support it |
|---|---|
| A chain driven by a script gives the same quality as nested coordinators, with fewer failures | Similar jobs run both ways: verified units, repairs, lost reports |
| Nested coordinators save tokens on very long plans | Cost of the whole tree of agents per verified unit. One uncontrolled run suggested it |
| A coordinator is worth its cost only when decisions between units are frequent | Number of decisions per run, next to cost and human time |
| One worker can build a small group of similar units better than one worker for each | Cost and repairs per verified unit |
| In a second review, reading only the changes is enough | Errors found later in parts that did not change |
| Fewer units, matched to what a person can review, finish sooner | Time from start to **reviewed**, not to written |
| A reviewer from another model family finds more real errors | Proven findings and false alarms on the same changes |
| An automatic restart at a context limit is better than ending at a unit | Lost decisions, repairs, cost |
| Failures caused on purpose before a run prevent failures during it | Runs that stopped without a usable state |

## Tool ideas

A tool is built only when real use shows the problem that it solves. Two tools came before the trials: [`run_units.py`](harnesses/claude-code.md#a-chain-of-sessions-with-run_unitspy), because a chain without a person cannot exist without it, and [`context_alarm.py`](harnesses/claude-code.md#the-context-alarm), because no built-in function warns the agent. Both are small, and the trials decide if they stay.

These are still ideas:

- a check that a project is ready for a run: tests, permissions, isolation;
- a script check of a plan: IDs, dependencies, missing checks, shared files;
- a morning report built from Git, exit codes and logs;
- a warning when a harness page or a research note is old.

## Not now

| Not built | Reason |
|---|---|
| A score that chooses the run shape | The evidence does not support numbers |
| Data files and schemas for methods and claims | Pages and research notes are enough for the present size |
| Graphical interface, database, hosted service | Outside the aim of the [vision](vision.md) |
| Pages for many harnesses | Each one needs regular checks. Contributions are welcome |
| A driver with parallel writers, its own database or automatic repair | `run_units.py` stops at the first problem on purpose. More would need proof from real use |
| Our own task tracker or scheduler | Existing tools cover it: see [external tools](research/external-tools.md) |
