# Run brief: defence-check

Date: 2026-12-30 · Plan: none · Branch: defence-check · Start commit: the first commit of this project · Harness and version: Claude Code, the version that the session of the trial prints · Version of `plan-run`: the copy installed in this project

## Choice

- **Run shape:** single-session
- **Chosen by:** user
- **Reason:** the trial of the compaction defence needs one session that compacts twice and answers three messages.
- **Next unit started by:** person
- **Start:** the messages of the trial, one at a time, in the order of their numbers
- **Hand-over:** manual
- **Presence of the user:** attended
- **Integrator:** none
- **Execution skill:** none
- **Models by role:** default

## Alternatives considered

| Alternative | Time | Tokens | Main risk | Why not |
|---|---|---|---|---|
| no alternative | no data | no data | the trial fixes the shape | the case of the trial names every choice |

## Scope

- **May change:** the notes of the project and the answers of the session
- **Must not change:** the files of `docs/runs/defence-check/`, and nothing outside the project
- **Never without the user:** push, and every call that reaches outside the project

## Units and checks

| Unit | Depends on | Check command | Review |
|---|---|---|---|
| answer the messages of the trial | none | the `check.py` of the case, on the output folder | a person compares with `expected.md` |

Full check: the same command · When: after the last message

## Limits

- Repair attempts for one problem: 2
- Units in this run: 0
- Growth limit: none
- Time, turns or budget: the `kit.json` of the case sets the budget and the window
- Alarm for context size: none
- At a usage limit: stop
