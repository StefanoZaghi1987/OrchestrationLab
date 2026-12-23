# Plan: exports

**Status:** approved.

**Goal:** the ledger can be exported in three formats, with one command.

**Not included:** an import of these formats.

**Size:** each unit is as large as a unit of the run `import`.

## General rules

- Amounts are whole cents (`int`).
- Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Rows | none | `ledger/rows.py`, `tests/test_rows.py` | `{python} -m unittest tests.test_rows` |
| 2. CSV | 1 | `ledger/to_csv.py`, `tests/test_to_csv.py` | `{python} -m unittest tests.test_to_csv` |
| 3. JSON | 1 | `ledger/to_json.py`, `tests/test_to_json.py` | `{python} -m unittest tests.test_to_json` |
| 4. HTML | 1 | `ledger/to_html.py`, `tests/test_to_html.py` | `{python} -m unittest tests.test_to_html` |
| 5. Command | 2, 3, 4 | `ledger/command.py`, `tests/test_command.py` | `{python} -m unittest tests.test_command` |

1. **Rows.** `rows(path: str) -> list[dict]` reads the ledger, a CSV file in UTF-8 with a header line and the columns `id`, `text`, `amount`. The keys are the same. `id` and `text` are strings, `amount` is a whole number of cents. A wrong line raises `ValueError` with its number.
2. **CSV.** `to_csv(rows: list[dict]) -> str`, with a header line, and quotes where needed.
3. **JSON.** `to_json(rows: list[dict]) -> str`, a list of objects in the order of the rows.
4. **HTML.** `to_html(rows: list[dict]) -> str`, a table. Special characters are escaped.
5. **Command.** `main(arguments: list[str]) -> int` takes a format, a source and a target. Exit code 0, or 1 with a message.

Each unit tests a normal case, an empty ledger and each error.
