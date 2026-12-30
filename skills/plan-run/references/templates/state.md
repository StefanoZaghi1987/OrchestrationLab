# State: <run>

Updated: <date and time> · Plan: <path> · Run brief: <path> · Branch: <branch>

**Run:** <open | closed by the user, date and reason>

This file says where the run is **now**. Overwrite it. Git keeps the history. If it disagrees with the code or the checks, trust them and correct this file.

**Last verified commit:** <hash> · **Next step:** <the exact action>

## Units

States: not started, in progress, blocked, failed, done. "Done" needs a check result. If a task tracker holds the units, name it here and remove the table. Keep only what the tracker cannot hold.

| Unit | State | Check result, commit, and review if asked | Worker: ID, branch, folder |
|---|---|---|---|
| <id and name> | <state> | <command, result, commit, review result> | <only while it runs> |

**Final review:** <not asked | not done | done at commit <hash>: result>

## Decisions to confirm

| Decision | Reason | If it is wrong |
|---|---|---|
| <decision, and the unit> | <reason> | <what must change> |

## Open questions

| Question | Options, recommended first | Blocks |
|---|---|---|
| <question> | <options> | <units> |

## Checks not run and refused actions

- <check or action, unit, reason; write "none so far" if there are none>

## Minor findings

- <true finding that can wait: unit, place, consequence; write "none so far" if there are none>

## New work found

- <work, reason, and what happened: added, noted, or waiting for the user>

## For the next session

Only what the plan, the code and Git cannot show.

- **Failed attempts:** <what was tried, and why it failed>
- **Warnings:** <traps, unstable tests, things that look wrong but are right>
