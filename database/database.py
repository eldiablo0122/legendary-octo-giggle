import sqlite3
from config import DB_PATH

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS accounts (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 category TEXT NOT NULL CHECK(category IN ('Asset','Liability','Equity','Revenue','Expense')),
 subtype TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS journal_entries (
 id INTEGER PRIMARY KEY, reference TEXT NOT NULL UNIQUE, entry_date TEXT NOT NULL,
 description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'posted' CHECK(status IN ('draft','posted','reversed')),
 reversal_of INTEGER REFERENCES journal_entries(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS journal_lines (
 id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL REFERENCES journal_entries(id),
 account_id INTEGER NOT NULL REFERENCES accounts(id), debit_cents INTEGER NOT NULL DEFAULT 0 CHECK(debit_cents >= 0),
 credit_cents INTEGER NOT NULL DEFAULT 0 CHECK(credit_cents >= 0), memo TEXT,
 CHECK ((debit_cents > 0 AND credit_cents = 0) OR (credit_cents > 0 AND debit_cents = 0))
);
CREATE TABLE IF NOT EXISTS parties (
 id INTEGER PRIMARY KEY, party_type TEXT NOT NULL CHECK(party_type IN ('customer','supplier')),
 name TEXT NOT NULL, email TEXT, phone TEXT, address TEXT, active INTEGER NOT NULL DEFAULT 1,
 UNIQUE(party_type, name)
);
CREATE TABLE IF NOT EXISTS documents (
 id INTEGER PRIMARY KEY, doc_type TEXT NOT NULL CHECK(doc_type IN ('invoice','bill')), number TEXT NOT NULL UNIQUE,
 party_id INTEGER NOT NULL REFERENCES parties(id), issue_date TEXT NOT NULL, due_date TEXT,
 total_cents INTEGER NOT NULL CHECK(total_cents > 0), paid_cents INTEGER NOT NULL DEFAULT 0 CHECK(paid_cents >= 0),
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','paid','void')), description TEXT, entry_id INTEGER REFERENCES journal_entries(id)
);
CREATE TABLE IF NOT EXISTS document_payments (
 id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES documents(id), payment_date TEXT NOT NULL,
 amount_cents INTEGER NOT NULL CHECK(amount_cents > 0), reference TEXT, entry_id INTEGER REFERENCES journal_entries(id)
);
CREATE INDEX IF NOT EXISTS ix_lines_account ON journal_lines(account_id);
CREATE INDEX IF NOT EXISTS ix_entries_date ON journal_entries(entry_date);
"""

DEFAULT_ACCOUNTS = [
 ("1000", "Cash", "Asset", "Current Asset"), ("1100", "Accounts Receivable", "Asset", "Current Asset"),
 ("2000", "Accounts Payable", "Liability", "Current Liability"), ("3000", "Owner Capital", "Equity", "Equity"),
 ("4000", "Sales Revenue", "Revenue", "Operating Revenue"), ("5000", "General Expenses", "Expense", "Operating Expense"),
]

class ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()

def connect(path=DB_PATH):
    con = sqlite3.connect(path, factory=ClosingConnection)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def initialize(path=DB_PATH):
    con = connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT OR IGNORE INTO accounts(code,name,category,subtype) VALUES (?,?,?,?)", DEFAULT_ACCOUNTS)
    con.commit(); con.close()
