"""Optional demonstration data. Run only against a disposable/local database."""
from database.database import initialize
from services.accounting_service import AccountingService

def load():
    initialize(); s = AccountingService()
    s.post_entry('2026-01-01', 'Sample owner investment', [{'account':'1000','debit':100000}, {'account':'3000','credit':100000}], 'SAMPLE-CAPITAL')
    s.post_entry('2026-01-02', 'Sample office expense', [{'account':'5000','debit':30000}, {'account':'1000','credit':30000}], 'SAMPLE-EXPENSE')
    s.post_entry('2026-01-03', 'Sample revenue', [{'account':'1000','debit':50000}, {'account':'4000','credit':50000}], 'SAMPLE-REVENUE')

if __name__ == '__main__':
    load(); print('Sample entries posted. Do not run this in a real company file.')
