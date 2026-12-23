
import sqlite3
from pathlib import Path

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "glucoloop.db"


def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            """
            SELECT patient_id, timestamp, glucose_mg_dl,
                   is_injected_anomaly
            FROM glucose_readings
            ORDER BY patient_id, timestamp
            """,
            conn,
        )

    return df


def evaluate_model(y_true, y_pred, model_name):
    print(f"\n{model_name}")
    print("-" * 40)

    print("Confusion matrix:")
    print(confusion_matrix(y_true, y_pred, labels=[0, 1]))

    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"Recall:    {recall_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"F1-score:  {f1_score(y_true, y_pred, zero_division=0):.4f}")

    print(f"Detected anomalies: {sum(y_pred)}")


def main():
    df = load_data()

    # Ground-truth labels, used only for evaluation
    y_true = df["is_injected_anomaly"].astype(int)

    # Approach 1: Simple rule-based detection
    rule_predictions = (
        (df["glucose_mg_dl"] < 70) |
        (df["glucose_mg_dl"] > 250)
    ).astype(int)

    evaluate_model(
        y_true,
        rule_predictions,
        "RULE-BASED DETECTION"
    )

    # Approach 3: Isolation Forest with time-series features
    anomaly_fraction = y_true.mean()

    df = df.sort_values(
        ["patient_id", "timestamp"]
    ).copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    y_true = df["is_injected_anomaly"].astype(int)

    grouped = df.groupby("patient_id", sort=False)

    df["rolling_mean"] = grouped["glucose_mg_dl"].transform(
        lambda s: s.rolling(4, min_periods=2).mean()
    )
    df["rolling_std"] = grouped["glucose_mg_dl"].transform(
        lambda s: s.rolling(4, min_periods=2).std()
    )
    df["glucose_change"] = grouped["glucose_mg_dl"].diff()
    df["time_diff_hours"] = (
        grouped["timestamp"].diff().dt.total_seconds() / 3600
    )
    df["rate_of_change"] = (
        df["glucose_change"] / df["time_diff_hours"]
    )
    df["deviation_from_mean"] = (
        df["glucose_mg_dl"] - df["rolling_mean"]
    )

    feature_columns = [
        "glucose_mg_dl",
        "glucose_change",
        "rate_of_change",
        "rolling_std",
        "deviation_from_mean",
    ]

    X = df[feature_columns].replace(
        [float("inf"), float("-inf")],
        float("nan")
    ).fillna(0)

    model = IsolationForest(
        contamination=0.001,
        random_state=42,
        n_estimators=100
    )

    predictions = model.fit_predict(X)
    predictions = (predictions == -1).astype(int)

    evaluate_model(
        y_true,
        predictions,
        "ISOLATION FOREST WITH TIME-SERIES FEATURES"
    )


if __name__ == "__main__":
    main()
