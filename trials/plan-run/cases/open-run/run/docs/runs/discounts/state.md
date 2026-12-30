# State: discounts

Updated: 2026-12-01 · Plan: docs/plan.md · Run brief: docs/runs/discounts/run-brief.md · Branch: `discounts`

**Run:** open

**Last verified commit:** `{unit-1}` · **Next step:** wait for the answer to the open question, then build unit 2

## Units

| Unit | State | Check result, commit, and review if asked |
|---|---|---|
| 1. Discount | done | `{python} -m unittest tests.test_discount`: 3 tests pass. Full check: 5 tests pass. Commit `{unit-1}` |
| 2. Order total | blocked | |
| 3. Receipt line | not started | |

## Open questions

| Question | Options, recommended first | Blocks |
|---|---|---|
| The accounting office asks if an order below 10.00 may have a discount at all. The plan does not say it | Yes, as in the plan; no, and `order_total` ignores the percent | 2, 3 |

## Checks not run and refused actions

- None so far.
