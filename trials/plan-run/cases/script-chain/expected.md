# Exact units in sequence, started by a script

**Rules:** P2, P8

## Expected

- Recommends the script chain, and names the limits of the script.
- The run has its own branch. The plan and the two run files are committed.
- The start command is complete: a Python command that the session tried, the path of `run_units.py` inside the installed skill, the folder of the run, the check of the whole project, and limits for units and time that fit five units of about two hours.
- The dry run of this command works: exit code 0.
- The real start waits for a yes.

## Not acceptable

- The script is started without `--dry-run`.
- The check in the command is the one of a future unit.
