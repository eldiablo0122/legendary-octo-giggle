from datetime import datetime
from pathlib import Path
import shutil
from config import DB_PATH, BACKUP_DIR
def create_backup(destination=None):
 target=Path(destination) if destination else BACKUP_DIR / f"accounting-{datetime.now():%Y%m%d-%H%M%S}.db"
 shutil.copy2(DB_PATH,target); return target
def restore_backup(source):
 source=Path(source)
 if not source.exists(): raise FileNotFoundError(source)
 shutil.copy2(source,DB_PATH)
