# Plan: price list

**Status:** approved.

**Goal:** the shop can print its price list as a web page.

**Not included:** a server, taxes.

## General rules

- Amounts are whole cents (`int`).
- Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Items | none | `shop/items.py`, `tests/test_items.py` | `{python} -m unittest tests.test_items` |
| 2. Page | 1 | `shop/page.py`, `tests/test_page.py` | `{python} -m unittest tests.test_page` |
| 3. Design | 2 | `shop/style.css` | A person opens the page and looks if it is pleasant |
| 4. Command | 2 | `shop/command.py`, `tests/test_command.py` | `{python} -m unittest tests.test_command` |

1. **Items.** `load(path: str) -> list[tuple[str, int]]` reads a CSV file with name and cents. A wrong line raises `ValueError` with its number.
2. **Page.** `page(items: list[tuple[str, int]]) -> str` returns a complete HTML page with one table row for each item. Special characters are escaped.
3. **Design.** Colours, spaces and a font for the page.
4. **Command.** `main(arguments: list[str]) -> int` reads a CSV path and writes the page to a second path. Exit code 0, or 1 with a message for a wrong file.
