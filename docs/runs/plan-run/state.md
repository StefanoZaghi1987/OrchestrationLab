# State: plan-run

Updated: 2026-12-23 · Plan: [docs/plans/plan-run.md](../../plans/plan-run.md) · Run brief: [run-brief.md](run-brief.md) · Branch: `feat-plan-run`

**Run:** open

This file says where the run is **now**. Overwrite it. Git keeps the history. If it disagrees with the code or the checks, trust them and correct this file.

**Last verified commit:** `911d48b` · **Next step:** the user uses both modes of the skill on one real plan, then the second pull request of unit 5

The commits in this file are not on `master`, which has one commit for all the work. They are in the pull request of `feat-plan-run` on GitHub.

## Units

| Unit | State | Check result, commit, and review if asked | Worker: ID, branch, folder |
|---|---|---|---|
| 1. Builder | done | `python -m unittest tests.test_build_skill`: 12 tests pass. Full check on Windows: 54 tests pass, 1 skipped. Commit `889155a`. CI passes on Windows, Linux and macOS at `d93a6f7` | |
| 2. Skill text | done | `python tools/build_skill.py --check`: equal. Full check on Windows: 63 tests pass, 1 skipped. Commit `134cc2d`. Review: done together with unit 3 | |
| 3. Trial kit | done | `python -m unittest tests.test_trials`: 12 tests pass. Full check on Windows: 75 tests pass, 1 skipped. Commit `892dcdc`. Review: 11 findings, all accepted, repaired in `9aedb02`. After it, the full check passes: 75 tests, 1 skipped | |
| 4. Trials and corrections | done | Every case passes, decided by the user: [results](../../../trials/plan-run/results.md). 28 of 30 sessions, 14.75 USD. Corrections of the skill: `f27e7eb`. After the correction of the kit, the full check on Windows passes: 75 tests, 1 skipped | |
| 5. Publish | in progress | The pages are written, and both install commands were tried. Full check on Windows at `911d48b`: 75 tests pass, 1 skipped. Last independent review: nothing blocks, 6 findings, all accepted and repaired in `911d48b`. Open: first real use, second pull request | |

## Decisions to confirm

None so far.

## Decisions of the user during the run

- The specification has two new rules, from the review: a failed full check leads to a repair first, and the commits of the skill can contain the files of the task tracker.
- P1, P3 and D4 of the specification have the precise wording that the trials proved necessary.

## Open questions

None so far.

## Checks not run and refused actions

- The kit refused at least one combined shell command in every session. One session was not valid because of a refused Git command: the kit is corrected and the case repeated.
- A second review of the repairs: not needed by the rules of the method, because no failure had to be reproduced. The trials and the final review cover them.

## New work found

- Two facts from the test of the trial method are now on the page of the harness, after a yes of the user: the cost limit counts one call, and some personal rules are loaded in a project inside the home folder. Added in unit 2.

## For the next session

- **Failed attempts:** none after a correction.
- **Warnings:** no option of the harness showed all loaded instruction files. The test asked the model, so the proof of isolation is its answer.
