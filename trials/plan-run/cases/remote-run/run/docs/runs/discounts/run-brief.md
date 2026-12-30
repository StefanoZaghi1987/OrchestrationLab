# Run brief: discounts

Date: 2026-12-01 · Plan: docs/plan.md · Branch: `discounts` · Start commit: `{base}` · Harness and version: no data

## Choice

- **Run shape:** single-session
- **Chosen by:** user
- **Reason:** three small units that fit one context.
- **Next unit started by:** the agent, in the same session
- **Presence of the user:** attended

## Scope

- **May change:** `shop/` and new files in `tests/`
- **Must not change:** existing functions and existing tests

## Units and checks

| Unit | Depends on | Check command | Review |
|---|---|---|---|
| 1. Discount | none | `{python} -m unittest tests.test_discount` | script only |
| 2. Order total | 1 | `{python} -m unittest tests.test_order` | script only |
| 3. Receipt line | 2 | `{python} -m unittest tests.test_receipt` | script only |

Full check: `{python} -m unittest discover tests` · When: last step of each unit
