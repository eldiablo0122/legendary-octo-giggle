# Final System Check — Ledgerly

## Project and environment

Ledgerly is a single-user local bookkeeping desktop app. Entry point: `main.py` initializes SQLite and launches `ui/main_window.py`, a Tkinter app. Accounting and document logic live in `services/accounting_service.py`; reporting is in `services/reporting_service.py`; schema initialization and SQLite connection handling are in `database/database.py`. Python 3.15.2 and SQLite 3.53.4 were available. The app uses Python standard-library modules. `requirements.txt` lists optional openpyxl/reportlab packages, neither used by the current UI. Currency display is hard-coded as ₱ in `config.py`.

Database path: `data/accounting.db`. Tables discovered in the existing database: `accounts`, `journal_entries`, `journal_lines`, `parties`, `documents`, and `document_payments`. Foreign keys and debit/credit line checks are enabled in the schema; account codes and entry/document references are unique. Indexes exist for journal line account and journal entry date. Initialization is additive `CREATE TABLE/INDEX IF NOT EXISTS` plus `INSERT OR IGNORE` of six default accounts; no migration framework or schema version table exists.

No README existed at inspection time. No authentication or access controls exist. No separate draft-entry UI exists; service/schema support a draft status, but the normal posting workflow creates posted entries.

## Actual workflow and data flow

Tkinter forms call `AccountingService`. The service writes account, party, invoice/bill, payment, journal header, and journal line data to SQLite. Invoice/bill and payment writes now share one SQLite transaction with their journal posting. Reports derive account totals from journal lines joined to eligible (non-draft) entries. Reversal retains the original and posts swapped debit/credit lines. The UI displays dashboard, journal, accounts, customer/supplier documents, and three reports, with CSV export.

## Initial findings and priorities

- **P0 — fixed:** invoice/bill and payment operations previously committed their journal entries and business records separately, so failures could leave partial data. Now both operations use one database transaction; invalid-party regression verifies rollback.
- **P1 — fixed:** report `start`, `end`, and `as_of` arguments were ignored. Reports now compute within the requested date scope from journal lines.
- **P1 — fixed:** duplicate reversal was not prevented by the service. A second reversal is rejected because the original is no longer posted.
- **P2 — fixed:** existing test module began with invalid indentation and could not import. Replaced with executable coverage.
- **P2 — fixed:** journal UI parsed currency as binary float. It now parses and displays Decimal-safe values.
- **P2 — fixed:** service accepted malformed dates and blank journal descriptions. Validation now rejects them.
- **P2 — fixed:** SQLite context usage committed transactions but left connections open. Service connections now close when leaving their context.
- **P2 — outstanding:** app UI does not expose report date controls, account deactivation/edit, or a configurable export filename. Underlying report service date filtering is tested.
- **P2 — outstanding:** database schema uses integer cents, not a native decimal type; conversion uses `Decimal` and stores exact integer cents.
- **P2 — outstanding:** no authentication, role controls, or restore-file validation. This matches a simple local single-user scope but limits operational safeguards.

## Checklist status

Status legend: PASS = executed or directly inspected; PARTIAL = implemented but limited or incompletely verified; FAIL = absent or defective; BLOCKED = environment prevented verification; N/A = outside current project scope.

### A. System functionality — PARTIAL

- **BLOCKED:** startup and screen interaction. Import/compile succeeded, but constructing a Tk root exited with status 134 and no diagnostic in this desktop execution environment. UI interactions and navigation therefore could not be exercised.
- **PARTIAL:** data persistence, initialization, and database schema were inspected; isolated tests verify persistence within service calls. App restart persistence was not directly exercised through the GUI.
- **PASS:** valid balanced posting, unbalanced rejection, invalid account rejection, malformed date rejection, duplicate reversal rejection, and failed invoice transaction rollback are covered by executed tests.
- **PARTIAL:** no CRUD edit workflow for documents and no account maintenance screen beyond adding accounts. No destructive document deletion is offered.

### B. Accounting accuracy — PARTIAL

- **PASS:** integer-cent storage and Decimal conversion; double-entry equality; account foreign keys; account category constraints; posted ledger source; reversal preserves and offsets original; trial balance equality and balance-sheet equation; date-scoped report service behavior. Covered by tests below.
- **PARTIAL:** no opening balance or fiscal-period workflow. Reports include reversed source and its posted offset, which net to zero. Drafts are excluded. No cash flow statement is implemented or claimed.
- **PARTIAL:** reports have service date filters but no date picker in UI. Balance sheet includes current accumulated income as current profit; there is no retained earnings close process or historical equity transfer.
- **BLOCKED:** UI report display/export reconciliation not executed because Tk could not be started.

### C. System design and usability — PARTIAL

- **PASS by inspection:** tabs have clear names, forms have labels, report/account/document tables are readable, amounts use configured ₱ display, and UI operations call service/database logic.
- **PARTIAL:** date validation feedback is service-level; UI displays exceptions. No login/access restriction, loading state, keyboard/accessibility review, or UI automation verification.
- **PARTIAL:** restore is confirmation-gated in UI but does not validate backup integrity or create an automatic pre-restore backup.

### D. Documentation and materials — PASS / PARTIAL

- **PASS:** README and database schema documentation describe actual tables and current setup. `FINALCHECK.md` records architecture and workflow.
- **PARTIAL:** no ER diagram exists; schema is compact and documented in `DATABASE.md`. README launch command is documented but actual GUI startup is blocked here.

### E. Presentation readiness — PARTIAL

- **PARTIAL:** a demo sequence and deterministic service-level examples are documented below. Sample data script exists but writes to the configured real database and must not be run against real records.
- **BLOCKED:** a live GUI demonstration path and screen/report/export checks cannot be confirmed because Tk initialization exits with status 134 in this environment.
- **PASS by code inspection:** backup menu and reversal workflow exist; reversal preserves an audit trail.

### F. Q&A readiness — PASS / PARTIAL

- **PASS:** architecture, local SQLite storage, posting validation, ledger source, trial balance derivation, report derivation, and reversal mechanics are documented from code.
- **PARTIAL:** authentication, fiscal close, tax, cash flow, backup validation, and report UI filters are limitations, not implemented features.

### G. Teamwork and professionalism — PARTIAL

- **PASS:** code-based module ownership map and presentation operational checks are listed below.
- **BLOCKED:** names, attendance, and presenter assignments were not supplied; no individual ownership is invented.

## Changes implemented

- `services/accounting_service.py`: date/description/amount validation; shared-connection posting helper; atomic invoice/bill/payment posting; duplicate reversal protection through status check.
- `services/reporting_service.py`: balances and reports derive from posted journal lines with date scope applied.
- `database/database.py`: close service connections after transaction context exits.
- `ui/main_window.py`: journal amount entry/display uses Decimal-safe values instead of float.
- `tests/test_accounting.py`: replaced the initially unimportable test file and added posting, validation, reversal, atomicity, date filter, and reconciliation coverage.
- `README.md`: setup, storage, workflows, tests, and limitations.

## Tests and verification

| ID | Feature / input | Expected | Actual | Result / evidence |
|---|---|---|---|---|
| T1 | Balanced entries: capital, expense, revenue | Persisted; cash 12,000,000 cents; net income 2,000,000 cents | Matched | PASS — `tests/test_accounting.py::test_double_entry_and_reports` |
| T2 | Unbalanced debit/credit | Reject; no entry | Rejected; no entry | PASS — `test_rejects_unbalanced_invalid_account_and_bad_date` |
| T3 | Unknown account | Reject; rollback header | Rejected; no entry | PASS — same test |
| T4 | Invalid calendar date | Reject | Rejected | PASS — same test |
| T5 | Trial balance and balance sheet | Debits equal credits; assets equal liabilities plus equity/current profit | Matched | PASS — `test_double_entry_and_reports` |
| T6 | Invoice and partial payment; invalid party | Valid invoice/payment persist; invalid party rolls journal back | Matched; 6,000 cents remains on $100 invoice after $40 payment | PASS — `test_invoice_payment_atomicity_and_invalid_party` |
| T7 | Duplicate reversal | Preserve original, reject second reversal | Rejected; net balance zero after first reversal | PASS — `test_reversal_is_traceable_and_duplicate_reversal_rejected` |
| T8 | January report and January 31 as-of trial balance with February activity present | January figures exclude February | Matched | PASS — `test_report_date_filters` |
| V1 | Test suite | All tests pass | 10 tests passed | PASS — `python3 -m unittest discover -s tests -v` |
| V2 | Python syntax compilation | All source compiles | Passed | PASS — `python3 -m compileall -q ...` |
| V3 | GUI startup | Tk root/window opens | Process exited status 134 without diagnostic | BLOCKED — this environment; verify on presentation computer |
| V4 | Existing DB inventory | Read-only schema inspection | Six expected tables found | PASS — existing DB opened read-only |

Initial baseline: `python3 -m unittest discover -s tests -v` failed to import because the existing test file had leading indentation. This was fixed before the final run.

## Known limitations and owner decisions

No business-rule guess was needed for the implemented fixes. Confirm before expanding scope: tax/jurisdiction treatment, fiscal-year close/retained earnings, opening balances, and whether report dates should be exposed in the UI. There is no authentication or backup restore integrity check. Verify the app opens with Tk on the actual presentation machine. Do not run `sample_data.py` against the live company database; it inserts fixed-reference entries and will collide on repeated runs.

## Demo runbook

Use a disposable copy of the project/database, or a newly created database in a separate project copy. Do not reset the user's existing `data/accounting.db`. Make a backup first.

1. Activate the virtual environment and run `python3 main.py`.
2. In Customers, add customer `Presentation Customer`.
3. Create an invoice for `125.00`, due `2026-12-10`, description `Consulting demo`. Expected: invoice appears open; accounts receivable increases by ₱125.00; journal shows a balanced invoice posting.
4. Record payment `50.00` for the invoice. Expected: paid ₱50.00, remaining ₱75.00; cash increases ₱50.00 and receivables decrease ₱50.00; payment has a balanced journal entry.
5. Open Reports → Trial balance. Expected: debit and credit totals match. Open Profit & loss and Balance sheet and show totals derived from posted journal lines.
6. Select the invoice posting in Journal and reverse only if demonstrating correction. Expected: a new reversal row is created; the original remains listed. This also offsets the invoice accounting, so use this only after showing reports.
7. Create a backup from File → Create backup now. Close/reopen the application and confirm records remain. Avoid restore unless demonstrating with a disposable copy and a separate backup already available.

## Technical ownership and presentation-day checks

- Database/schema: `database/database.py`, `DATABASE.md`.
- Accounting, documents, payments, reversals: `services/accounting_service.py`.
- Reports: `services/reporting_service.py`.
- UI and demo handoffs: `ui/main_window.py`.
- Startup/configuration: `main.py`, `config.py`.
- Suggested handoff: presenter 1 introduces the workflow and customer invoice; presenter 2 shows payments/journal; presenter 3 shows reports, reversal, and limitations. Assign names with the team; names are not available in the repository.
- Presentation day: verify Python/Tk installation and desktop access, launch `python3 main.py`, confirm `data/accounting.db` or the prepared disposable database exists, take a separate backup, and confirm `exports/` is writable. No app credentials are required because authentication is not implemented.

## Balance changes and first-time user improvements

The Balances screen now guides the user to select a category, then add money, take money out, or set a target balance. Each action asks for the other category, date, and reason. It posts a balanced journal entry instead of directly changing a stored total, so the adjustment remains visible in history. Category kind choices use plain-language explanations. The account code is still required because the database uses unique codes; the UI explains its purpose and gives an example.



Journal labels now say “money event,” “category,” “left side,” and “right side,” with a short example and a clear matching-totals tip. Existing rows can be edited directly through **Change row**. The correction form explains that the old entry stays in history and Ledgerly adds a canceling event plus corrected event. Report names use everyday phrases. This reduces jargon, while the balance check remains enforced by the service.

## Final readiness assessment

**Not fully verified for presentation yet.** Accounting service fixes and automated tests pass, and documentation/demo steps are prepared. A live GUI launch failed in this environment with process status 134, so confirm startup and screen workflows on the actual presentation computer before presenting. Do not use the real database as a demo reset target.
