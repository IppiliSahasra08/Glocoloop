
import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "glucoloop.db"


def get_glucose_data(patient_id):

    with sqlite3.connect(DB_PATH) as conn:

        query = """
        SELECT patient_id, timestamp, glucose_mg_dl
        FROM glucose_readings
        WHERE patient_id = ?
        ORDER BY timestamp
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(patient_id,)
        )

    df["timestamp"] = pd.to_datetime(df["timestamp"])

    return df


def calculate_metrics(df):

    if df.empty:
        raise ValueError("No glucose readings available.")

    glucose = df["glucose_mg_dl"].dropna()

    if glucose.empty:
        raise ValueError("No valid glucose measurements.")

    # Configurable illustrative reference range.
    lower_bound = 70
    upper_bound = 180

    metrics = {
        "mean_glucose": round(glucose.mean(), 2),

        "median_glucose": round(glucose.median(), 2),

        "std_deviation": round(glucose.std(), 2),

        "minimum": round(glucose.min(), 2),

        "maximum": round(glucose.max(), 2),

        "time_in_range_pct": round(
            glucose.between(
                lower_bound,
                upper_bound
            ).mean() * 100,
            2
        ),

        "below_range_pct": round(
            (glucose < lower_bound).mean() * 100,
            2
        ),

        "above_range_pct": round(
            (glucose > upper_bound).mean() * 100,
            2
        ),

        "total_readings": len(glucose)
    }

    return metrics


def create_time_series_features(df):

    df = df.copy()

    df = df.sort_values("timestamp")

    # Rolling window: four readings = approximately one hour
    df["rolling_mean"] = (
        df["glucose_mg_dl"]
        .rolling(window=4, min_periods=2)
        .mean()
    )

    df["rolling_std"] = (
        df["glucose_mg_dl"]
        .rolling(window=4, min_periods=2)
        .std()
    )

    # Difference from previous reading
    df["glucose_change"] = (
        df["glucose_mg_dl"].diff()
    )

    # Rate of change in mg/dL per hour
    time_difference = (
        df["timestamp"].diff().dt.total_seconds() / 3600
    )

    df["rate_of_change"] = (
        df["glucose_change"] / time_difference
    )

    return df


if __name__ == "__main__":

    patient_id = "P014"

    df = get_glucose_data(patient_id)

    metrics = calculate_metrics(df)

    features = create_time_series_features(df)

    print("\nPATIENT METRICS")

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nTIME SERIES FEATURES")

    print(features.head(10).to_string(index=False))
