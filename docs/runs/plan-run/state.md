# State: plan-run

Updated: 2026-12-22 · Plan: [docs/plans/plan-run.md](../../plans/plan-run.md) · Run brief: [run-brief.md](run-brief.md) · Branch: `feat-plan-run`

**Run:** open

This file says where the run is **now**. Overwrite it. Git keeps the history. If it disagrees with the code or the checks, trust them and correct this file.

**Last verified commit:** `134cc2d` · **Next step:** repair the proven findings of the review of units 2 and 3

## Units

| Unit | State | Check result, commit, and review if asked | Worker: ID, branch, folder |
|---|---|---|---|
| 1. Builder | done | `python -m unittest tests.test_build_skill`: 12 tests pass. Full check on Windows: 54 tests pass, 1 skipped. Commit `889155a`. CI on macOS: not run yet | |
| 2. Skill text | done | `python tools/build_skill.py --check`: equal. Full check on Windows: 63 tests pass, 1 skipped. Commit `134cc2d`. Review: due together with unit 3 | |
| 3. Trial kit | in progress | `python -m unittest tests.test_trials`: 12 tests pass. Full check on Windows: 75 tests pass, 1 skipped. Commit `892dcdc`. Review: running | |
| 4. Trials and corrections | not started | | |
| 5. Publish | not started | | |

## Decisions to confirm

None so far.

## Open questions

None so far.

## Checks not run and refused actions

- CI on macOS, unit 1: it needs a push. Waiting for the user.

## New work found

- Two facts from the test of the trial method are now on the page of the harness, after a yes of the user: the cost limit counts one call, and some personal rules are loaded in a project inside the home folder. Added in unit 2.

## For the next session

- **Failed attempts:** none.
- **Warnings:** no option of the harness showed all loaded instruction files. The test asked the model, so the proof of isolation is its answer.
