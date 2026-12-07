"""Launch the local accounting desktop application."""
from database.database import initialize
from ui.main_window import AccountingApp

if __name__ == '__main__':
    initialize()
    AccountingApp().mainloop()
