# Database schema

The application stores its SQLite file at `data/accounting.db`. Foreign keys are enabled on every connection.

| Table | Purpose |
|---|---|
| `accounts` | Chart of accounts; code is unique and category is constrained to the five accounting classes. |
| `journal_entries` | Entry header, status, reference, dates, and reversal linkage. |
| `journal_lines` | Debit/credit legs. Each leg is one-sided by a database check. |
| `parties` | Customers and suppliers. |
| `documents` | Invoices and bills, linked to their posting entry. |
| `document_payments` | Payment history and posting entry. |

