
import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "synthetic"

DB_PATH = BASE_DIR / "data" / "glucoloop.db"


def initialize_database():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id TEXT PRIMARY KEY,
            age INTEGER,
            diabetes_type TEXT,
            monitoring_frequency TEXT
        );

        CREATE TABLE IF NOT EXISTS glucose_readings (
            reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            glucose_mg_dl REAL,
            source TEXT,
            is_injected_anomaly INTEGER DEFAULT 0,
            FOREIGN KEY(patient_id)
                REFERENCES patients(patient_id)
        );

        CREATE TABLE IF NOT EXISTS lifestyle_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            date TEXT NOT NULL,
            meal_carbs_g REAL,
            activity_minutes INTEGER,
            sleep_hours REAL,
            medication_taken INTEGER,
            FOREIGN KEY(patient_id)
                REFERENCES patients(patient_id)
        );
        """)


def load_data():

    patients = pd.read_csv(DATA_DIR / "patients.csv")
    glucose = pd.read_csv(DATA_DIR / "glucose_readings.csv")
    lifestyle = pd.read_csv(DATA_DIR / "lifestyle_logs.csv")

    if "is_injected_anomaly" not in glucose.columns:
        raise ValueError("Regenerate glucose data with anomaly labels.")

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        # Clear existing records in dependency order
        conn.execute("DELETE FROM glucose_readings")
        conn.execute("DELETE FROM lifestyle_logs")
        conn.execute("DELETE FROM patients")

        # Insert new records without replacing table schemas
        patients.to_sql(
            "patients", conn,
            if_exists="append", index=False
        )

        glucose.to_sql(
            "glucose_readings", conn,
            if_exists="append", index=False
        )

        lifestyle.to_sql(
            "lifestyle_logs", conn,
            if_exists="append", index=False
        )

    print("Database populated successfully!")


if __name__ == "__main__":
    initialize_database()
    load_data()
