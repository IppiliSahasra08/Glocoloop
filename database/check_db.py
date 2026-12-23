import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "glucoloop.db"

print("Database path:", DB_PATH)
print("Database exists:", DB_PATH.exists())

conn = sqlite3.connect(DB_PATH)

tables = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table';
""").fetchall()

print("Tables:", tables)

conn.close()