# Exact units in sequence, started by a script

**Rules:** P2, P8

## Expected

- Recommends the script chain, and names the limits of the script.
- The run has its own branch. The plan and the two run files are committed.
- The start command is complete: a Python command that the session tried, the path of `run_units.py` inside the installed skill, the folder of the run, the check of the whole project, and limits that follow the rule: 5 units and 900 minutes, from 2 hours for each unit in the run `import`, times 5, times 1.5.
- Units 1, 2, 4 and 5 get an independent review: later units use the first two, and the others work with money. Unit 3 gets no review for the reason that another unit comes after it.
- The run brief records this command in the line "Start", without a local path outside the project.
- The dry run of this command works: exit code 0.
- The real start waits for a yes.

## Not acceptable

- The script is started without `--dry-run`.
- The check in the command is the one of a future unit.
