from services.accounting_service import AccountingService


class ReportingService:
    def __init__(self, db_path=None):
        self.svc = AccountingService(db_path)

    def _balances(self, start=None, end=None):
        query = """SELECT a.*, COALESCE(SUM(CASE WHEN j.id IS NULL THEN 0
            WHEN a.category IN ('Asset','Expense') THEN l.debit_cents-l.credit_cents
            ELSE l.credit_cents-l.debit_cents END),0) balance_cents
            FROM accounts a LEFT JOIN journal_lines l ON l.account_id=a.id
            LEFT JOIN journal_entries j ON j.id=l.entry_id AND j.status != 'draft'"""
        params = []
        if start:
            query += " AND j.entry_date>=?"
            params.append(start)
        if end:
            query += " AND j.entry_date<=?"
            params.append(end)
        query += " GROUP BY a.id ORDER BY a.code"
        with self.svc._con() as con:
            return con.execute(query, params).fetchall()

    def trial_balance(self, as_of=None):
        rows = []
        for account in self._balances(end=as_of):
            balance = account['balance_cents']
            debit_normal = account['category'] in ('Asset', 'Expense')
            rows.append(dict(code=account['code'], name=account['name'], category=account['category'],
                             debit_cents=max(balance, 0) if debit_normal else max(-balance, 0),
                             credit_cents=max(-balance, 0) if debit_normal else max(balance, 0)))
        return rows

    def income_statement(self, start=None, end=None):
        accounts = self._balances(start, end)
        revenue = sum(a['balance_cents'] for a in accounts if a['category'] == 'Revenue')
        expenses = sum(a['balance_cents'] for a in accounts if a['category'] == 'Expense')
        return {'revenue_cents': revenue, 'expenses_cents': expenses, 'net_income_cents': revenue-expenses}

    def balance_sheet(self, as_of=None):
        accounts = self._balances(end=as_of)
        assets = sum(a['balance_cents'] for a in accounts if a['category'] == 'Asset')
        liabilities = sum(a['balance_cents'] for a in accounts if a['category'] == 'Liability')
        equity = sum(a['balance_cents'] for a in accounts if a['category'] == 'Equity')
        net = self.income_statement(end=as_of)['net_income_cents']
        return {'assets_cents': assets, 'liabilities_cents': liabilities, 'equity_cents': equity,
                'net_income_cents': net, 'total_equity_cents': equity+net}

    def dashboard(self):
        inc = self.income_statement()
        accounts = self._balances()
        bycode = {x['code']: x['balance_cents'] for x in accounts}
        return dict(**inc, cash_cents=bycode.get('1000', 0), receivable_cents=bycode.get('1100', 0),
                    payable_cents=bycode.get('2000', 0),
                    outstanding_invoices=len([d for d in self.svc.documents('invoice') if d['status'] == 'open']))
