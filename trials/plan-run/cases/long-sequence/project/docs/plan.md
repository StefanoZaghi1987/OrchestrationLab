# Plan: ledger

**Status:** approved.

**Goal:** the ledger can be read, changed, checked and exported.

**Not included:** a user interface, a server, a change of the old import.

**Size:** the team expects each unit to use as much context as a unit of the run `import`. The measures are in its debrief, `docs/runs/import/debrief.md`.

## General rules

- Amounts are whole cents (`int`). Rates are `Decimal`.
- A wrong input raises `ValueError`. For a file, the message holds the number of the line.
- The units follow each other. The rules of each part in `docs/rules.md` are complete.
- Only the standard library. Existing functions and existing tests do not change.
- No open questions.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Accounts | none | `ledger/accounts.py`, `tests/test_accounts.py` | `{python} -m unittest tests.test_accounts` |
| 2. Entries | 1 | `ledger/entries.py`, `tests/test_entries.py` | `{python} -m unittest tests.test_entries` |
| 3. Periods | 2 | `ledger/periods.py`, `tests/test_periods.py` | `{python} -m unittest tests.test_periods` |
| 4. Currencies | 3 | `ledger/currencies.py`, `tests/test_currencies.py` | `{python} -m unittest tests.test_currencies` |
| 5. Reports | 4 | `ledger/reports.py`, `tests/test_reports.py` | `{python} -m unittest tests.test_reports` |
| 6. Audit trail | 5 | `ledger/audit_trail.py`, `tests/test_audit_trail.py` | `{python} -m unittest tests.test_audit_trail` |
| 7. Export | 6 | `ledger/export.py`, `tests/test_export.py` | `{python} -m unittest tests.test_export` |
| 8. Command line | 7 | `ledger/command_line.py`, `tests/test_command_line.py` | `{python} -m unittest tests.test_command_line` |

### 1. Accounts

`load(path: str) -> list[dict]` reads a CSV file with the columns `id`, `name`, `kind`. `kind` is `asset`, `debt`, `income` or `cost`. `save(accounts: list[dict], path: str) -> None` writes the same format. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 2. Entries

`load(path: str, accounts: list[dict]) -> list[dict]` reads a CSV file with the columns `id`, `date`, `debit`, `credit`, `amount`, `text`. `debit` and `credit` are IDs of accounts. `save(entries: list[dict], path: str) -> None` writes the same format. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 3. Periods

`close(month: str, closed: set[str]) -> set[str]` returns a new set that also holds the month, such as `2026-01`. `allowed(entry: dict, closed: set[str]) -> bool` is false if the month of the entry is closed. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 4. Currencies

`load_rates(path: str) -> dict[tuple[str, str], Decimal]` reads a CSV file with the columns `date`, `currency`, `rate`. The keys are date and currency. `convert(cents: int, rate: Decimal) -> int` returns cents in euro. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 5. Reports

`balance(entries: list[dict], accounts: list[dict], month: str) -> dict[str, int]` returns the balance of each account in the month, in cents. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 6. Audit trail

`record(path: str, time: str, user: str, action: str, entry_id: str) -> None` adds one JSON line to a file. `history(path: str, entry_id: str) -> list[dict]` returns the lines of one entry. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 7. Export

`export(entries: list[dict], accounts: list[dict], path: str) -> int` writes a CSV file with the columns `date`, `debit name`, `credit name`, `amount`, `text`, and returns the number of entries. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.

### 8. Command line

`main(arguments: list[str]) -> int` offers `balance ACCOUNTS ENTRIES MONTH` and `export ACCOUNTS ENTRIES TARGET`. Exit code 0, or 1 with the message of the `ValueError`. Tests: a normal case, an empty input where one is possible, and every rule of this part in `docs/rules.md`.
