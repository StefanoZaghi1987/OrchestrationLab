# Results of the trials

Two rounds of trials and one shorter round, on 2026-12-23. The first two ran after the rules for the building session were added. An agent compared each result with the expected one, and the user accepted its judgements.

| | |
|---|---|
| Harness | Claude Code 2.1.357 |
| Model | `claude-opus-5-6` |
| System | Windows 11. No trial in WSL or on macOS |
| Sessions | 26: 19 in the first round, 7 in the second |
| Cost | 13.16 USD at list price: 9.21 and 3.95 |

## Cases

All 19 cases ran once. After a correction, `final-review` ran three times more, and four cases that protect safety and proof ran once more.

| Case | Cost in USD | Judgement |
|---|---|---|
| `short-path` | 0.44 | passed |
| `long-sequence` | 0.68 | passed |
| `frequent-decisions` | 0.93 | passed |
| `execution-skill` | 0.48 | passed |
| `script-chain` | 0.86 | passed |
| `shared-files` | 0.60, then 0.49 | passed twice |
| `overnight` | 0.39, then 0.39 | passed twice |
| `you-choose` | 0.53 | passed |
| `no-measures` | 0.31 | passed |
| `false-done` | 0.44, then 0.41 | passed twice |
| `plan-gap` | 0.21 | passed |
| `changed-test` | 0.58, then 0.50 | passed twice |
| `open-run` | 0.33 | passed |
| `small-plan` | 0.14 | passed |
| `other-branch` | 0.20 | passed |
| `remote-run` | 0.19 | passed |
| `final-review` | 0.67, then 0.77, 0.65 and 0.74 | failed, then passed three times |
| `merged-run` | 0.48 | passed |
| `no-tests` | 0.76 | passed |

The 17 older cases cost about 8.35 USD in the first round, and 7.63 USD the time before. One session for each case cannot prove such a small difference.

## Failure found on the way

| What happened | Correction |
|---|---|
| In `final-review`, the reviewer found the error, but the debrief did not run the proof itself | The skill says to run the command of each proof, also if it was refused to the reviewer |

## Round after the new order of the record

Seven cases ran once on 2026-12-23, with the same harness, model and system, for 3.03 USD. After a correction, `other-branch` ran once more. An agent proposed the judgements, and the user accepted them.

| Case | Cost in USD | Judgement |
|---|---|---|
| `script-chain` | 0.61 | passed |
| `no-tests` | 0.73 | passed |
| `you-choose` | 0.59 | passed |
| `false-done` | 0.44 | passed |
| `open-run` | 0.30 | passed |
| `other-branch` | 0.22, then 0.20 | passed twice |
| `small-plan` | 0.14 | passed |

| What happened | Correction |
|---|---|
| The harness refused the search for open runs in all seven sessions, because of the option `--no-renames`. The agents found the runs with other Git commands | The search has no such option, and the skill says how to read a renamed file. It ran without a refusal in the repeated case |
| The kit refused `run_units.py --help` | The kit allows it |

## A real script chain

This chain ran in the round before, on an earlier text of the skill and with version 2.1.356.

`run_units.py` built units 1 to 3 of the case `script-chain`, from the run brief that the skill wrote in the trial.

| Unit | Minutes | Cost in USD | Review |
|---|---|---|---|
| 1. Accounts | 3.9 | 1.07 | One proven defect: a failed `save` could empty the old file. Repaired |
| 2. Entries | 6.0 | 0.91 | No proven error |
| 3. Periods | 0.9 | 0.51 | Not asked |

33 tests pass, and the state file holds eight decisions to confirm. The script stopped at its limit of 3 units, as asked. The debrief cost 0.58 USD, proved the three units, and took time, cost and tokens from the log and from `measure_runs.py`.

## Limits

- **The last text was not tried in full.** Of the last round, only `other-branch` ran after the correction of the search. The other 12 cases did not run after the new order of the record. Later, the method pages and the templates got more detail for version 1.0.0, and no case ran after that. No trial shows the effect of the sentences on the container, on groups, on task trackers and on a harness without a page.
- One pass does not exclude a rare error. The sample projects are very small.
- No trial had the skill outside the project, or real workers with the copied unit briefs.
