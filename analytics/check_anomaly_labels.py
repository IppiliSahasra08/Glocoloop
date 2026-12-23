
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "glucoloop.db"

with sqlite3.connect(DB_PATH) as conn:
    columns = conn.execute(
        "PRAGMA table_info(glucose_readings)"
    ).fetchall()

    print("DATABASE COLUMNS:")
    for column in columns:
        print(column[1])

    if "is_injected_anomaly" in [column[1] for column in columns]:
        result = conn.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(is_injected_anomaly) AS anomalies
            FROM glucose_readings
        """).fetchone()

        print("\nLABEL COUNTS:")
        print("Total readings:", result[0])
        print("Injected anomalies:", result[1])
    else:
        print("\nis_injected_anomaly is missing from SQLite.")
