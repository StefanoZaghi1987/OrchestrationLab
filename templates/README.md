# Templates

Copy the files you need into the project where the run happens. The examples in this repository use the folder `docs/`. Remove the parts that do not apply: a short file that is true is better than a complete one that nobody reads.

| Template | Written by | When |
|---|---|---|
| [run-brief.md](run-brief.md) | Agent and user | Before the run |
| [unit-brief.md](unit-brief.md) | Coordinator or script | Before a worker starts a unit |
| [unit-report.md](unit-report.md) | Worker | At the end of a unit |
| [state.md](state.md) | The session that owns the run | Before and after each unit, and when a decision or question appears; the file is overwritten |
| [debrief.md](debrief.md) | Agent | At the end of the run, or at a planned stop |

A single session needs the run brief, the state file (or your task tracker) and the debrief. The unit files are for runs with workers.

The reasons behind them are in [the method](../docs/method/README.md).
