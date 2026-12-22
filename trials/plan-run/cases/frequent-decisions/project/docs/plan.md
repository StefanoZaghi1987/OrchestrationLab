# Plan: ledger

**Status:** approved.

**Goal:** the ledger can be read, changed, checked and exported.

**Not included:** a user interface, a server, a change of the old import.

**Size:** each unit is as large as a unit of the run `import`. It has about 60 rules from the accounting office to read and to test.

**After almost every unit** the user looks at the result with the accounting office and chooses texts, names of columns and limits for warnings. These choices do not change the interfaces or the checks of the plan. The next unit receives them in its task.

## General rules

- Amounts are whole cents (`int`).
- The units follow each other. Each one uses the module of the unit before it.
- Existing tests do not change.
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

### 1. Accounts

Read and store accounts. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It uses only the standard library. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 2. Entries

Read and store entries. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 1 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 3. Periods

Open and close a period. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 2 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 4. Currencies

Convert amounts with a daily rate. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 3 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 5. Reports

Total for each account and period. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 4 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 6. Audit trail

Record each change. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 5 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.

### 7. Export

Write the ledger as CSV. The module offers `load(path: str) -> list[dict]` and `save(rows: list[dict], path: str) -> None`. Every row is a dictionary with text keys. A wrong row raises `ValueError` with the number of the line. It reads the output of unit 6 with its `load`. Tests: a normal file, an empty file, a wrong row, and every rule of the unit in `docs/rules.md`.
