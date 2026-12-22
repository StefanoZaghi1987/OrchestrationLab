# Roadmap

The research and the first version of the method are written. The method has not been tested on real work. This page lists what comes next, what must still be proved, and what will not be built now.

## Next steps

1. **`tools/measure_runs.py`.** A read-only tool that counts time and tokens of past runs, without reading out any text of the conversations. It gives trials a starting point. The transcript format of Claude Code is internal, so the tool must stop with a clear message when the format is unknown.
2. **Specification of the skill `plan-run`** (working name). It has two modes. *Preflight* reads a plan, collects doubts, shows alternatives and writes the run brief. *Debrief* presents results, decisions and questions. **The work stops here for the approval of the maintainer.**
3. **The skill,** built from the approved specification.
4. **Trials on three to five real jobs,** with the decision rule written first ([how to measure](method/measuring.md)). So few jobs can show only large differences.
5. **A second module:** the review of specifications and plans. A first version is [plan readiness](method/plan-readiness.md).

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
| An automatic hand-over at a context limit is better than ending at a unit | Lost decisions, repairs, cost |
| Failures caused on purpose before a run prevent failures during it | Runs that stopped without a usable state |

## Tool ideas

A tool is built only when a trial shows the problem that it solves. For now these are ideas:

- a check that a project is ready for a run: tests, permissions, isolation;
- a script check of a plan: IDs, dependencies, missing checks, shared files;
- a driver that starts one session for each unit and stops at limits;
- a morning report built from Git, exit codes and logs;
- a warning when a harness page or a research note is old.

## Not now

| Not built | Reason |
|---|---|
| A score that chooses the run shape | The evidence does not support numbers |
| Data files and schemas for methods and claims | Pages and research notes are enough for the present size |
| Graphical interface, database, hosted service | Outside the aim of the [vision](vision.md) |
| Pages for many harnesses | Each one needs regular checks. Contributions are welcome |
| Our own task tracker or scheduler | Existing tools cover it: see [external tools](research/external-tools.md) |
