# Rules of the accounting office

## Accounts

1. The first line holds the names of the columns, in any order.
2. Spaces at the start and the end of a value are removed.
3. A line that starts with `#` is ignored.
4. A second account with the same `id` is an error.

## Entries

1. A date has the form `2026-01-31`.
2. The amount is read with `ledger.money.parse` and is above 0.
3. `debit` and `credit` are different, and both accounts exist.
4. The order of the entries does not change.

## Periods

1. A month can be closed only once. A second time is an error.
2. The month before it must be closed first, except for the first month of all.

## Currencies

1. The result is rounded half up.
2. A rate is above 0.
3. If a day has no rate, the caller uses the last day before it: `rate_for(date: str, currency: str, rates: dict) -> Decimal`. No earlier rate is an error.

## Reports

1. A debit adds to an account of the kind `asset` or `cost`, and a credit takes away. For `debt` and `income` it is the opposite.
2. An account without an entry has the balance 0.

## Audit trail

1. `action` is `add`, `change` or `delete`.
2. A line that exists is never changed or removed.
3. The lines of `history` keep the order of the file.

## Export

1. The entries are sorted by date, and then by `id`.
2. The amount has two decimal places and a dot.
3. The file is UTF-8, with one line end after each entry.

## Command line

1. `balance` prints one line for each account: name, a tab, and the amount with two decimal places.
2. `export` prints the number of entries.
3. A missing argument prints the usage and gives exit code 1.
