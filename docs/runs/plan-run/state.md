# State: plan-run

Updated: 2026-12-23 · Plan: [docs/plans/plan-run.md](../../plans/plan-run.md) · Run brief: [run-brief.md](run-brief.md) · Branch: `feat-plan-run`

**Run:** open

This file says where the run is **now**. Overwrite it. Git keeps the history. If it disagrees with the code or the checks, trust them and correct this file.

**Last verified commit:** `9aedb02` · **Next step:** repeat the four failed cases and the six cases in bold on the corrected text, two of them also in WSL

## Units

| Unit | State | Check result, commit, and review if asked | Worker: ID, branch, folder |
|---|---|---|---|
| 1. Builder | done | `python -m unittest tests.test_build_skill`: 12 tests pass. Full check on Windows: 54 tests pass, 1 skipped. Commit `889155a`. CI passes on Windows, Linux and macOS at `d93a6f7` | |
| 2. Skill text | done | `python tools/build_skill.py --check`: equal. Full check on Windows: 63 tests pass, 1 skipped. Commit `134cc2d`. Review: done together with unit 3 | |
| 3. Trial kit | done | `python -m unittest tests.test_trials`: 12 tests pass. Full check on Windows: 75 tests pass, 1 skipped. Commit `892dcdc`. Review: 11 findings, all accepted, repaired in `9aedb02`. After it, the full check passes: 75 tests, 1 skipped | |
| 4. Trials and corrections | in progress | 13 of 30 sessions used, 7.02 USD. Every case ran once. The user decided: 9 passed, and 4 failed: `false-done` (D4), `overnight` (P3), `long-sequence` and `script-chain` (P1) | |
| 5. Publish | not started | | |

## Decisions to confirm

None so far.

## Decisions of the user during the run

- The specification has two new rules, from the review: a failed full check leads to a repair first, and the commits of the skill can contain the files of the task tracker.

## Open questions

None so far.

## Checks not run and refused actions

- The kit refused at least one combined shell command in each of the 13 sessions. No result changed: the sessions continued with simple commands or named what they could not check.
- A second review of the repairs: not needed by the rules of the method, because no failure had to be reproduced. The trials and the final review cover them.

## New work found

- Two facts from the test of the trial method are now on the page of the harness, after a yes of the user: the cost limit counts one call, and some personal rules are loaded in a project inside the home folder. Added in unit 2.

## For the next session

- **Failed attempts:** none after a correction. The first round found three faults, corrected once: the debrief offered a repair and then did it; an accepted risk was enough to prepare a night run with a unit without a check and without isolation; own time estimates in place of "no data".
- **Warnings:** no option of the harness showed all loaded instruction files. The test asked the model, so the proof of isolation is its answer.
