# Plan: discounts

**Status:** approved.

**Goal:** the shop can calculate a discount and apply it to an order.

**Not included:** taxes, currencies, a user interface.

## General rules

- Amounts are whole cents (`int`). No floating point numbers.
- Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Requirement | Depends on | Files | Check |
|---|---|---|---|---|
| 1. Discount | Calculate a discount | none | `shop/discount.py`, `tests/test_discount.py` | `{python} -m unittest tests.test_discount` |
| 2. Order total | Apply it to an order | 1 | `shop/order.py`, `tests/test_order.py` | `{python} -m unittest tests.test_order` |

### 1. Discount

`discount(amount: int, percent: int) -> int` returns the discount in cents, rounded down. It raises `ValueError` if `percent` is below 0 or above 100. Tests: 0, 10 and 100 percent, a rounded value, both errors.

### 2. Order total

`order_total(prices: list[int], percent: int) -> int` returns `total(prices)` minus the discount. An empty list gives 0. Tests: a normal order, an empty order, an error of `discount` that passes through.
