import os
import shutil
import sqlite3
from datetime import datetime


def get_sqlite_connection(db_path: str) -> sqlite3.Connection:
    """Open a reusable sqlite3 connection with foreign keys enabled."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def backup_sqlite_database(db_path: str, backup_dir: str | None = None) -> str | None:
    """Create a safe online backup of the SQLite database."""
    if not os.path.exists(db_path):
        return None
    target_dir = backup_dir or os.path.join(os.path.dirname(db_path), "backups")
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(target_dir, f"apexauto_backup_{stamp}.db")
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(backup_path)
    try:
        with dst:
            src.backup(dst)
    finally:
        dst.close()
        src.close()
    return backup_path


def migrate_legacy_db_if_needed(legacy_path: str, target_path: str) -> None:
    """Preserve existing user data by copying legacy vehicle_service.db to apexauto.db once."""
    if not os.path.exists(target_path) and os.path.exists(legacy_path):
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        shutil.copy2(legacy_path, target_path)


def _column_exists(conn: sqlite3.Connection, table_name: str, column_name: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(r["name"] == column_name for r in rows)


def ensure_sqlite_migrations(db_path: str) -> None:
    """Safely add new columns to existing SQLite tables without erasing existing data."""
    if not os.path.exists(db_path):
        return
    conn = get_sqlite_connection(db_path)
    try:
        with conn:
            if not _column_exists(conn, "users", "preferred_language"):
                conn.execute("ALTER TABLE users ADD COLUMN preferred_language VARCHAR(10) NOT NULL DEFAULT 'en'")
            if not _column_exists(conn, "vehicles", "vehicle_type"):
                conn.execute("ALTER TABLE vehicles ADD COLUMN vehicle_type VARCHAR(20) NOT NULL DEFAULT 'car'")
            if not _column_exists(conn, "invoices", "discount"):
                conn.execute("ALTER TABLE invoices ADD COLUMN discount FLOAT NOT NULL DEFAULT 0.0")
    finally:
        conn.close()
