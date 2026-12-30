# Templates

Copy the files you need into the project where the run happens. Keep the files of one run together, for example in `docs/runs/<name>/`. Do not write secrets in them: everyone who can read the repository can read them. Write paths relative to the root of the project, with `/`: then the files also work [on another system](../method/several-systems.md). Remove the parts that do not apply: a short file that is true is better than a complete one that nobody reads.

| Template | Written by | When |
|---|---|---|
| [run-brief.md](run-brief.md) | Agent and user | Before the run |
| [unit-brief.md](unit-brief.md) | Coordinator or script | Before a worker starts a unit |
| [unit-report.md](unit-report.md) | Worker | At the end of a unit |
| [state.md](state.md) | The session that owns the run | Before and after each unit, and when a decision or question appears; the file is overwritten |
| [debrief.md](debrief.md) | Agent | At the end of the run, or at a planned stop |

One more file is not for a single run: [agent-rule.md](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/templates/agent-rule.md) is a short text for the instruction file of your project. It tells every session to choose a run shape before it starts a plan.

A single session needs the run brief, the state file (or your task tracker) and the debrief. The unit files are for runs with workers: put an empty copy of both in the folder of the run, where the coordinator finds them on every system.

The reasons behind them are in [the method](../method/README.md).
