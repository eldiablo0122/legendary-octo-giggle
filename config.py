from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "accounting.db"
EXPORT_DIR = BASE_DIR / "exports"
BACKUP_DIR = BASE_DIR / "backups"
for directory in (DATA_DIR, EXPORT_DIR, BACKUP_DIR):
    directory.mkdir(exist_ok=True)

CURRENCY = "₱"
