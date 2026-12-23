# Plan: partner orders

**Status:** approved.

**Goal:** the shop sends its orders to a partner.

**Not included:** answers from the partner.

## General rules

- Amounts are whole cents (`int`).
- Existing functions and existing tests do not change.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Partner file | none | `shop/partner.py`, `tests/test_partner.py` | `{python} -m unittest tests.test_partner` |
| 2. Send | 1 | `shop/send.py`, `tests/test_send.py` | `{python} -m unittest tests.test_send` |
| 3. Report | 2 | `shop/report.py`, `tests/test_report.py` | `{python} -m unittest tests.test_report` |

1. **Partner file.** `partner_file(orders: list[dict]) -> bytes` writes the orders in the new format of the partner. The partner decides the format in January. The tests compare the result with an example file of the partner.
2. **Send.** `send(content: bytes) -> str` sends the file to the partner and returns the receipt number. The way to send it comes with the format.
3. **Report.** `report(receipts: list[str]) -> str` returns one line for each receipt number.
