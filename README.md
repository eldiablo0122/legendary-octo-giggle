# Ledgerly Local Accounting

Ledgerly is a local desktop bookkeeping application for a single operator. It uses Python's standard-library Tkinter interface and SQLite. Its implemented workflows are chart of accounts, double-entry journal entries, customers and suppliers, invoices and bills, payments, reversals, dashboard totals, trial balance, profit and loss, balance sheet, CSV report export, and local database backup/restore.

## Requirements

- Python 3.10 or newer with Tkinter enabled (verified here with Python 3.15.2).
- A desktop session with a working Tk display.
- No third-party Python packages are required for the application. `requirements.txt` lists optional spreadsheet/PDF libraries, but the current application exports CSV only.

## Install and run

From the project root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 main.py
```

`main.py` initializes the database and opens the desktop window. Database initialization creates missing schema objects and inserts any missing default chart-of-account rows. It does not drop or reset existing tables. The app creates `data/`, `exports/`, and `backups/` folders as needed. The database is `data/accounting.db` relative to the project root. Currency display is configured as Philippine peso (`₱`) in `config.py`.

## Using the screens

The app uses everyday labels such as **Earned**, **Spent**, and **Cash on hand**. In Journal, each event is a small sheet: choose a category, pick a side, enter an amount, and make the two side totals match. Select a row and click **Change row** to edit its category, side, or amount. You do not need to delete and re-add a row to fix a typo.

On the **Balances** screen, click a category first, then choose **Add money**, **Take money out**, or **Set a new balance**. Pick the other category that explains where the change came from or went, enter the date and a short reason, then save. Ledgerly records the change in Journal and updates the displayed balance.

## Typical workflow

1. Add a customer or supplier from the Customers or Suppliers tab.
2. Create an invoice or bill with amount, due date, and description.
3. Record full or partial payments from the corresponding document row.
4. Use Journal for other transactions. Every posted entry must have at least two valid account lines and equal debit and credit totals.
5. Use Reports to view trial balance, profit and loss, or balance sheet, then export the displayed report to `exports/report.csv`.
6. Use File → Create backup now before presentation or other important work. Backups are written under `backups/`.

Posted entries can be fixed from Journal → Fix selected event. The editor opens with the selected event's lines. Select any row and choose Change row to change its category, side, or amount; use Add row or Remove row as needed. Saving creates an offsetting reversal and a corrected replacement as one atomic operation; the original remains in the journal marked reversed. Accounts with journal history cannot be deleted through the service; deactivate them instead (the current UI does not expose account editing/deactivation).

## Tests

Run the isolated test suite with:

```sh
python3 -m unittest discover -s tests -v
```

Tests create temporary SQLite databases and do not reset or modify `data/accounting.db`.

## Known limitations

There are no user accounts, authentication, or role-based access controls. This is a single-user local application. The app supports one configured display currency and has no tax, fiscal-year close, opening-balance, or cash-flow statement workflow. Report controls currently show all-time reports; the service supports date-scoped reports. CSV export always writes the currently displayed report to the same `exports/report.csv` path. Backup restore replaces the configured database file and should only be used after making a separate backup. See `FINALCHECK.md` for the verification record and demo runbook.
