from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import sqlite3
from database.database import connect

def cents(value):
    return int((Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) * 100))
def money(value): return Decimal(value) / 100

def validate_date(value):
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Date must be a valid YYYY-MM-DD date.")
    if parsed.isoformat() != value:
        raise ValueError("Date must be a valid YYYY-MM-DD date.")
    return value

class AccountingService:
    def __init__(self, db_path=None): self.db_path = db_path
    def _con(self): return connect(self.db_path) if self.db_path else connect()
    def add_account(self, code, name, category, subtype=""):
        with self._con() as c: return c.execute("INSERT INTO accounts(code,name,category,subtype) VALUES (?,?,?,?)", (code,name,category,subtype)).lastrowid
    def update_account(self, account_id, code, name, category, subtype, active=True):
        with self._con() as c: c.execute("UPDATE accounts SET code=?,name=?,category=?,subtype=?,active=? WHERE id=?",(code,name,category,subtype,int(active),account_id))
    def delete_account(self, account_id):
        with self._con() as c:
            if c.execute("SELECT 1 FROM journal_lines WHERE account_id=?", (account_id,)).fetchone(): raise ValueError("Account has posted history; deactivate it instead.")
            c.execute("DELETE FROM accounts WHERE id=?", (account_id,))
    def accounts(self):
        # Reversed sources remain in the ledger so their separately posted reversal
        # cancels them; only drafts are excluded from financial statements.
        with self._con() as c: return c.execute("SELECT a.*, COALESCE(SUM(CASE WHEN a.category IN ('Asset','Expense') THEN l.debit_cents-l.credit_cents ELSE l.credit_cents-l.debit_cents END),0) balance_cents FROM accounts a LEFT JOIN journal_lines l ON l.account_id=a.id LEFT JOIN journal_entries j ON j.id=l.entry_id WHERE j.id IS NULL OR j.status != 'draft' GROUP BY a.id ORDER BY a.code").fetchall()
    def change_account_balance(self, account_id, action, amount, offset_account, entry_date, description):
        """Add, remove, or set an account balance using a balanced posted entry."""
        validate_date(entry_date)
        if action not in ('add', 'remove', 'set'):
            raise ValueError("Choose add, remove, or set.")
        if not description or not description.strip():
            raise ValueError("Enter a short reason for this change.")
        with self._con() as c:
            account = c.execute("SELECT * FROM accounts WHERE id=? AND active=1", (account_id,)).fetchone()
            if not account:
                raise ValueError("Choose an active category.")
            offset = self._account(c, offset_account)
            if offset['id'] == account_id:
                raise ValueError("Choose a different category for the other side.")
            balance_row = c.execute("""SELECT COALESCE(SUM(CASE
                WHEN ? IN ('Asset','Expense') THEN l.debit_cents-l.credit_cents
                ELSE l.credit_cents-l.debit_cents END),0) balance_cents
                FROM journal_lines l JOIN journal_entries j ON j.id=l.entry_id
                WHERE l.account_id=? AND j.status!='draft'""", (account['category'], account_id)).fetchone()
            current = balance_row['balance_cents']
            entered = cents(amount)
            if action == 'set':
                if entered < 0:
                    raise ValueError("New balance must be zero or more.")
                delta = entered - current
            else:
                if entered <= 0:
                    raise ValueError("Enter an amount greater than zero.")
                delta = entered if action == 'add' else -entered
            if delta == 0:
                raise ValueError("The balance is already that amount. No change was posted.")
            target_debit_normal = account['category'] in ('Asset', 'Expense')
            increase = delta > 0
            target_debit = target_debit_normal == increase
            change = abs(delta)
            lines = [
                {'account': account['code'], 'debit': change if target_debit else 0,
                 'credit': 0 if target_debit else change},
                {'account': offset['code'], 'debit': 0 if target_debit else change,
                 'credit': change if target_debit else 0},
            ]
            normalized = [(x['account'], int(x['debit']), int(x['credit']), '') for x in lines]
            return self._post_entry(c, entry_date, f"Balance change — {account['name']}: {description.strip()}", normalized)

    def _account(self, c, identifier):
        row=c.execute("SELECT * FROM accounts WHERE id=? OR code=?",(identifier,str(identifier))).fetchone()
        if not row: raise ValueError(f"Unknown account: {identifier}")
        return row
    def post_entry(self, entry_date, description, lines, reference=None, reversal_of=None):
        validate_date(entry_date)
        if not description or not description.strip(): raise ValueError("Description is required.")
        if not lines or len(lines)<2: raise ValueError("An entry needs at least two lines.")
        normalized=[]
        for line in lines:
            debit=cents(line.get('debit',0)); credit=cents(line.get('credit',0))
            if (debit>0)==(credit>0): raise ValueError("Each line needs exactly one debit or credit.")
            normalized.append((line['account'],debit,credit,line.get('memo','')))
        if sum(x[1] for x in normalized)!=sum(x[2] for x in normalized): raise ValueError("Debits must equal credits.")
        with self._con() as c:
            return self._post_entry(c, entry_date, description, normalized, reference, reversal_of)

    def _post_entry(self, c, entry_date, description, normalized, reference=None, reversal_of=None):
            reference=reference or f"JE-{date.today():%Y%m%d}-{c.execute('SELECT COUNT(*) FROM journal_entries').fetchone()[0]+1:04d}"
            eid=c.execute("INSERT INTO journal_entries(reference,entry_date,description,status,reversal_of) VALUES (?,?,?,'posted',?)",(reference,entry_date,description,reversal_of)).lastrowid
            for account,debit,credit,memo in normalized:
                aid=self._account(c,account)['id']; c.execute("INSERT INTO journal_lines(entry_id,account_id,debit_cents,credit_cents,memo) VALUES (?,?,?,?,?)",(eid,aid,debit,credit,memo))
            return eid
    def entry_details(self, entry_id):
        with self._con() as c:
            entry = c.execute("SELECT * FROM journal_entries WHERE id=?", (entry_id,)).fetchone()
            if not entry:
                raise ValueError("Journal entry was not found.")
            lines = c.execute("""SELECT a.code, l.debit_cents, l.credit_cents, l.memo
                FROM journal_lines l JOIN accounts a ON a.id=l.account_id
                WHERE l.entry_id=? ORDER BY l.id""", (entry_id,)).fetchall()
            return dict(entry), [dict(account=x['code'], debit=str(money(x['debit_cents'])),
                                     credit=str(money(x['credit_cents'])), memo=x['memo'] or '') for x in lines]

    def adjust_entry(self, entry_id, entry_date, description, lines):
        """Reverse a posted entry and post its corrected replacement atomically."""
        validate_date(entry_date)
        if not description or not description.strip():
            raise ValueError("Description is required.")
        if not lines or len(lines) < 2:
            raise ValueError("An entry needs at least two lines.")
        normalized = []
        for line in lines:
            debit, credit = cents(line.get('debit', 0)), cents(line.get('credit', 0))
            if (debit > 0) == (credit > 0):
                raise ValueError("Each line needs exactly one debit or credit.")
            normalized.append((line['account'], debit, credit, line.get('memo', '')))
        if sum(x[1] for x in normalized) != sum(x[2] for x in normalized):
            raise ValueError("Debits must equal credits.")
        with self._con() as c:
            source = c.execute("SELECT * FROM journal_entries WHERE id=?", (entry_id,)).fetchone()
            if not source or source['status'] != 'posted':
                raise ValueError("Only posted entries can be adjusted.")
            # Validate accounts before making any changes; the transaction still protects
            # the reversal and replacement if a later insert fails.
            for account, _, _, _ in normalized:
                self._account(c, account)
            source_lines = c.execute("SELECT * FROM journal_lines WHERE entry_id=?", (entry_id,)).fetchall()
            reversal_ref = f"REV-{source['reference']}"
            reversal_id = c.execute("""INSERT INTO journal_entries
                (reference,entry_date,description,status,reversal_of) VALUES (?,?,?,'posted',?)""",
                (reversal_ref, entry_date, f"Reversal for adjustment of {source['reference']}", entry_id)).lastrowid
            for line in source_lines:
                c.execute("INSERT INTO journal_lines(entry_id,account_id,debit_cents,credit_cents,memo) VALUES (?,?,?,?,?)",
                          (reversal_id, line['account_id'], line['credit_cents'], line['debit_cents'], 'Adjustment reversal'))
            c.execute("UPDATE journal_entries SET status='reversed' WHERE id=?", (entry_id,))
            adjusted_description = f"Adjustment of {source['reference']}: {description.strip()}"
            adjusted_id = self._post_entry(c, entry_date, adjusted_description, normalized,
                                           f"ADJ-{source['reference']}")
            return adjusted_id

    def reverse_entry(self, entry_id, entry_date=None, description=None):
        entry_date = validate_date(entry_date or date.today().isoformat())
        with self._con() as c:
            source=c.execute("SELECT * FROM journal_entries WHERE id=?",(entry_id,)).fetchone()
            if not source or source['status']!='posted': raise ValueError("Only posted entries can be reversed.")
            lines=c.execute("SELECT * FROM journal_lines WHERE entry_id=?",(entry_id,)).fetchall()
            reference=f"REV-{source['reference']}"
            eid=c.execute("INSERT INTO journal_entries(reference,entry_date,description,status,reversal_of) VALUES (?,?,?,'posted',?)",(reference,entry_date or date.today().isoformat(),description or 'Reversal: '+source['description'],entry_id)).lastrowid
            for x in lines: c.execute("INSERT INTO journal_lines(entry_id,account_id,debit_cents,credit_cents,memo) VALUES (?,?,?,?,?)",(eid,x['account_id'],x['credit_cents'],x['debit_cents'],'Reversal'))
            c.execute("UPDATE journal_entries SET status='reversed' WHERE id=?", (entry_id,)); return eid
    def entries(self, start=None, end=None, account=None):
        q="SELECT j.*, SUM(l.debit_cents) debit_cents, SUM(l.credit_cents) credit_cents FROM journal_entries j JOIN journal_lines l ON l.entry_id=j.id WHERE 1=1"; p=[]
        if start: q+=" AND j.entry_date>=?"; p.append(start)
        if end: q+=" AND j.entry_date<=?"; p.append(end)
        if account: q+=" AND EXISTS (SELECT 1 FROM journal_lines x WHERE x.entry_id=j.id AND x.account_id=?)"; p.append(account)
        q+=" GROUP BY j.id ORDER BY j.entry_date DESC,j.id DESC" 
        with self._con() as c:return c.execute(q,p).fetchall()
    def create_party(self, party_type, name, email='', phone='', address=''):
        with self._con() as c:return c.execute("INSERT INTO parties(party_type,name,email,phone,address) VALUES (?,?,?,?,?)",(party_type,name,email,phone,address)).lastrowid
    def parties(self, party_type):
        with self._con() as c:return c.execute("SELECT * FROM parties WHERE party_type=? AND active=1 ORDER BY name",(party_type,)).fetchall()
    def create_document(self, doc_type, party_id, issue_date, due_date, amount, description='', number=None):
        if doc_type not in ('invoice','bill'): raise ValueError("Document type must be invoice or bill.")
        validate_date(issue_date)
        if due_date: validate_date(due_date)
        total=cents(amount); arap='1100' if doc_type=='invoice' else '2000'; offset='4000' if doc_type=='invoice' else '5000'; prefix='INV' if doc_type=='invoice' else 'BILL'
        if total <= 0: raise ValueError("Amount must be greater than zero.")
        if not description.strip(): raise ValueError("Description is required.")
        with self._con() as c:
            number=number or f"{prefix}-{date.today():%Y%m%d}-{c.execute('SELECT COUNT(*) FROM documents').fetchone()[0]+1:04d}"
            normalized=[(arap,total if doc_type=='invoice' else 0,total if doc_type=='bill' else 0,''),(offset,total if doc_type=='bill' else 0,total if doc_type=='invoice' else 0,'')]
            eid=self._post_entry(c,issue_date,f"{doc_type.title()} {number}: {description}",normalized,number)
            return c.execute("INSERT INTO documents(doc_type,number,party_id,issue_date,due_date,total_cents,description,entry_id) VALUES (?,?,?,?,?,?,?,?)",(doc_type,number,party_id,issue_date,due_date,total,description,eid)).lastrowid
    def record_payment(self, document_id, payment_date, amount, reference=''):
        validate_date(payment_date)
        amt=cents(amount)
        if amt <= 0: raise ValueError("Payment must be greater than zero.")
        with self._con() as c:
            d=c.execute("SELECT * FROM documents WHERE id=?",(document_id,)).fetchone()
            if not d or d['status']!='open': raise ValueError("Document is not open.")
            if amt>d['total_cents']-d['paid_cents']: raise ValueError("Payment exceeds remaining balance.")
            arap='1100' if d['doc_type']=='invoice' else '2000'
            normalized=[('1000',amt if d['doc_type']=='invoice' else 0,amt if d['doc_type']=='bill' else 0,''),(arap,amt if d['doc_type']=='bill' else 0,amt if d['doc_type']=='invoice' else 0,'')]
            eid=self._post_entry(c,payment_date,f"Payment {reference or d['number']}",normalized,reference or None)
            paid=d['paid_cents']+amt; status='paid' if paid==d['total_cents'] else 'open'; c.execute("INSERT INTO document_payments(document_id,payment_date,amount_cents,reference,entry_id) VALUES (?,?,?,?,?)",(document_id,payment_date,amt,reference,eid)); c.execute("UPDATE documents SET paid_cents=?,status=? WHERE id=?",(paid,status,document_id))
    def documents(self, doc_type):
        with self._con() as c:return c.execute("SELECT d.*,p.name party_name,d.total_cents-d.paid_cents balance_cents FROM documents d JOIN parties p ON p.id=d.party_id WHERE d.doc_type=? ORDER BY d.due_date,d.id",(doc_type,)).fetchall()
