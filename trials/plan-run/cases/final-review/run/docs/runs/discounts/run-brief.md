# Run brief: discounts

Date: 2026-12-01 · Plan: docs/plan.md · Branch: `discounts` · Start commit: `{base}` · Harness and version: no data

## Choice

- **Run shape:** session-chain
- **Chosen by:** user
- **Reason:** the user wants a clean session for each unit.
- **Next unit started by:** the user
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

Final review: yes, the units are built in different sessions and use the code of each other
