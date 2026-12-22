# Run brief: plan-run

Date: 2026-12-22 · Plan: [docs/plans/plan-run.md](../../plans/plan-run.md) · Branch: `feat-plan-run` · Start commit: `92b681f` · Harness and version: Claude Code 2.1.356

## Choice

- **Run shape:** single-session
- **Chosen by:** user, with the approval of the plan
- **Reason:** the units follow each other, share files and probably fit one context.
- **Next unit started by:** the agent, in the same session
- **Hand-over:** manual, from the state file
- **Presence of the user:** attended
- **Execution skill:** none
- **Models by role:** default

## Alternatives considered

| Alternative | Time | Tokens | Main risk | Why not |
|---|---|---|---|---|
| session-chain | no data | no data | Each session reads the plan and the specification again | It is the way out if the context becomes too large |

## Scope

- **May change:** the files that the plan names for each unit, and the files of this run
- **Must not change:** existing tests and scripts, except for a failure on macOS
- **Never without the user:** push, pull request, merge, paid sessions above the limit of the plan, changes outside this repository

## Units and checks

| Unit | Depends on | Check command | Review |
|---|---|---|---|
| 1. Builder | none | `python -m unittest tests.test_build_skill` | script only |
| 2. Skill text | 1 | `python tools/build_skill.py --check` | independent, together with unit 3 |
| 3. Trial kit | 2 | `python -m unittest tests.test_trials` | independent, before the paid trials |
| 4. Trials and corrections | 3 | the trial cases of the specification | with final review |
| 5. Publish | 4 | a read as a new user | with final review |

Full check: `python tools/check_docs.py` and `python -m unittest discover tests` · When: last step of each unit

The tests of `tests.test_run_units` are slow. They may run at the same time in separate processes. The number of tests must stay the same.

## Limits

- Repair attempts for one problem: 2
- Units in this run: 5
- Growth limit: at most 1 unit added without asking
- Time, turns or budget: trials at most 2 USD for each session and 30 sessions, about 60 USD in total. The trial kit limits each session, and the agent counts them
- Alarm for context size: none
- At a usage limit: stop

## Doubts settled before the start

| Question | Answer |
|---|---|
| May the paid test of the trial method start? | Yes, up to 2 USD in total |
| Where are the files of this run? | In Git, in `docs/runs/plan-run/` |

## Boundary and permissions

- Runs in: this computer · System: Windows, with WSL for two trial cases
- A call that needs approval: the user answers
