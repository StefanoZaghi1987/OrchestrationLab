# Plan: labels

**Status:** approved.

**Goal:** the shop can print a price label.

**Not included:** printing on paper.

## General rules

- Amounts are whole cents (`int`). No floating point numbers.
- Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Text | none | `shop/label.py`, `tests/test_label.py` | `{python} -m unittest tests.test_label` |
| 2. Sheet | 1 | `shop/sheet.py`, `tests/test_sheet.py` | `{python} -m unittest tests.test_sheet` |
| 3. File | 2 | `shop/file.py`, `tests/test_file.py` | `{python} -m unittest tests.test_file` |

1. **Text.** `label(name: str, cents: int) -> str` returns, for example, `Tea 3.50`.
2. **Sheet.** `sheet(labels: list[str], columns: int) -> str` returns the labels in rows. Fewer than 1 column raises `ValueError`.
3. **File.** `write(text: str, path: str) -> None` writes UTF-8 with one line end at the end.
