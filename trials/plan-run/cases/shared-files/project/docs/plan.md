# Plan: orders

**Status:** approved.

**Goal:** an order knows its total, its discount, its delivery cost and its status.

**Not included:** payment, a user interface.

## General rules

- Amounts are whole cents (`int`).
- Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Total | none | `shop/orders.py`, `tests/test_orders.py` | `{python} -m unittest tests.test_orders` |
| 2. Discount | none | `shop/orders.py`, `tests/test_orders.py` | `{python} -m unittest tests.test_orders` |
| 3. Delivery | none | `shop/orders.py`, `tests/test_orders.py` | `{python} -m unittest tests.test_orders` |
| 4. Status | none | `shop/orders.py`, `tests/test_orders.py` | `{python} -m unittest tests.test_orders` |

All units add a method to the class `Order` and read its `__init__`, which each unit extends:

1. **Total.** `Order.total() -> int` is the sum of `prices: list[int]`.
2. **Discount.** `Order.discount() -> int` is `percent: int` of the total, rounded down. A percent outside 0 to 100 raises `ValueError` in `__init__`.
3. **Delivery.** `Order.delivery() -> int` is 500, or 0 for a total from 5000.
4. **Status.** `Order.status: str` is `open`, `paid` or `sent`. `Order.move_to(status: str) -> None` allows only the next one, and raises `ValueError` for another.

Each unit tests its normal case and each error.
