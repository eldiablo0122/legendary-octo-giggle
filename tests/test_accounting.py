import tempfile
import unittest
from pathlib import Path

from database.database import initialize
from services.accounting_service import AccountingService
from services.reporting_service import ReportingService


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / 'test.db'
        initialize(self.path)
        self.s = AccountingService(self.path)
        self.r = ReportingService(self.path)

    def test_double_entry_and_reports(self):
        self.s.post_entry('2026-01-01', 'Capital', [{'account':'1000','debit':'100000'}, {'account':'3000','credit':'100000'}])
        self.s.post_entry('2026-01-02', 'Expense', [{'account':'5000','debit':'30000'}, {'account':'1000','credit':'30000'}])
        self.s.post_entry('2026-01-03', 'Revenue', [{'account':'1000','debit':'50000'}, {'account':'4000','credit':'50000'}])
        d = self.r.dashboard()
        self.assertEqual(d['cash_cents'], 12000000)
        self.assertEqual(d['net_income_cents'], 2000000)
        tb = self.r.trial_balance()
        self.assertEqual(sum(x['debit_cents'] for x in tb), sum(x['credit_cents'] for x in tb))
        bs = self.r.balance_sheet()
        self.assertEqual(bs['assets_cents'], bs['liabilities_cents'] + bs['total_equity_cents'])

    def test_rejects_unbalanced_invalid_account_and_bad_date(self):
        with self.assertRaises(ValueError):
            self.s.post_entry('2026-01-01', 'bad', [{'account':'1000','debit':1},{'account':'3000','credit':2}])
        with self.assertRaises(ValueError):
            self.s.post_entry('2026-01-01', 'bad account', [{'account':'missing','debit':1},{'account':'3000','credit':1}])
        with self.assertRaises(ValueError):
            self.s.post_entry('2026-02-30', 'bad date', [{'account':'1000','debit':1},{'account':'3000','credit':1}])
        self.assertEqual(self.s.entries(), [])

    def test_adjustment_reverses_original_and_posts_corrected_entry_atomically(self):
        original = self.s.post_entry('2026-01-01', 'Office supplies',
                                     [{'account':'5000','debit':'10.00'}, {'account':'1000','credit':'10.00'}], 'EXP-1')
        entry, lines = self.s.entry_details(original)
        self.assertEqual(entry['reference'], 'EXP-1')
        self.assertEqual(lines[0]['debit'], '10')
        adjusted = self.s.adjust_entry(original, '2026-01-02', 'Corrected supplies amount',
                                       [{'account':'5000','debit':'12.00'}, {'account':'1000','credit':'12.00'}])
        self.assertEqual(self.s.entries()[0]['id'], adjusted)
        source = next(e for e in self.s.entries() if e['id'] == original)
        self.assertEqual(source['status'], 'reversed')
        self.assertEqual(self.r.income_statement()['expenses_cents'], 1200)
        self.assertEqual(len(self.s.entries()), 3)

    def test_failed_adjustment_leaves_source_unchanged(self):
        original = self.s.post_entry('2026-01-01', 'Office supplies',
                                     [{'account':'5000','debit':'10.00'}, {'account':'1000','credit':'10.00'}], 'EXP-2')
        with self.assertRaises(ValueError):
            self.s.adjust_entry(original, '2026-01-02', 'Unbalanced edit',
                                [{'account':'5000','debit':'12.00'}, {'account':'1000','credit':'10.00'}])
        source = next(e for e in self.s.entries() if e['id'] == original)
        self.assertEqual(source['status'], 'posted')
        self.assertEqual(len(self.s.entries()), 1)

    def test_reversal_is_traceable_and_duplicate_reversal_rejected(self):
        e = self.s.post_entry('2026-01-01', 'Capital', [{'account':'1000','debit':10},{'account':'3000','credit':10}])
        self.s.reverse_entry(e, '2026-01-02')
        self.assertEqual(self.r.dashboard()['cash_cents'], 0)
        with self.assertRaises(ValueError):
            self.s.reverse_entry(e, '2026-01-03')

    def test_invoice_payment_atomicity_and_invalid_party(self):
        party = self.s.create_party('customer', 'Acme')
        with self.assertRaises(Exception):
            self.s.create_document('invoice', 99999, '2026-01-01', '2026-01-31', 100, 'Work', 'INV-FAIL')
        self.assertEqual(self.s.entries(), [])
        doc = self.s.create_document('invoice', party, '2026-01-01', '2026-01-31', '100.00', 'Work')
        self.s.record_payment(doc, '2026-01-10', '40.00')
        self.assertEqual(self.s.documents('invoice')[0]['balance_cents'], 6000)
        with self.assertRaises(ValueError):
            self.s.record_payment(doc, '2026-01-10', '100.00')

    def test_add_remove_and_set_account_balance_create_balanced_entries(self):
        expense = next(a['id'] for a in self.s.accounts() if a['code']=='5000')
        self.s.change_account_balance(expense, 'add', '25.00', '1000', '2026-01-01', 'Snacks')
        balance = next(a['balance_cents'] for a in self.s.accounts() if a['code']=='5000')
        self.assertEqual(balance, 2500)
        self.s.change_account_balance(expense, 'set', '60.00', '1000', '2026-01-02', 'Correct count')
        balance = next(a['balance_cents'] for a in self.s.accounts() if a['code']=='5000')
        self.assertEqual(balance, 6000)
        self.s.change_account_balance(expense, 'remove', '10.00', '1000', '2026-01-03', 'Refund')
        balance = next(a['balance_cents'] for a in self.s.accounts() if a['code']=='5000')
        self.assertEqual(balance, 5000)
        tb = self.r.trial_balance()
        self.assertEqual(sum(x['debit_cents'] for x in tb), sum(x['credit_cents'] for x in tb))
        self.assertEqual(len(self.s.entries()), 3)

    def test_account_balance_change_rejects_same_offset_and_zero(self):
        expense = next(a['id'] for a in self.s.accounts() if a['code']=='5000')
        with self.assertRaises(ValueError):
            self.s.change_account_balance(expense, 'add', '5.00', '5000', '2026-01-01', 'Bad offset')
        with self.assertRaises(ValueError):
            self.s.change_account_balance(expense, 'add', '0', '1000', '2026-01-01', 'Zero')
        self.assertEqual(self.s.entries(), [])

    def test_trial_balance_keeps_abnormal_account_balances(self):
        self.s.post_entry('2026-01-01', 'Revenue adjustment', [{'account':'4000','debit':25},{'account':'1000','credit':25}])
        tb = self.r.trial_balance()
        self.assertEqual(sum(x['debit_cents'] for x in tb), 2500)
        self.assertEqual(sum(x['credit_cents'] for x in tb), 2500)

    def test_report_date_filters(self):
        self.s.post_entry('2026-01-01', 'Revenue one', [{'account':'1000','debit':100},{'account':'4000','credit':100}])
        self.s.post_entry('2026-02-01', 'Revenue two', [{'account':'1000','debit':200},{'account':'4000','credit':200}])
        self.assertEqual(self.r.income_statement('2026-01-01','2026-01-31')['revenue_cents'], 10000)
        tb = self.r.trial_balance('2026-01-31')
        self.assertEqual(next(x['debit_cents'] for x in tb if x['code']=='1000'), 10000)


if __name__ == '__main__':
    unittest.main()
