
import numpy as np
import pandas as pd
from pathlib import Path


# Reproducibility
RANDOM_SEED = 42
rng = np.random.default_rng(RANDOM_SEED)

NUM_PATIENTS = 30
NUM_DAYS = 14

OUTPUT_DIR = Path(__file__).parent / "synthetic"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_patient_profiles():
    patients = []

    for i in range(NUM_PATIENTS):
        patients.append({
            "patient_id": f"P{i + 1:03d}",
            "age": int(rng.integers(25, 75)),
            "diabetes_type": rng.choice(
                ["Type 1", "Type 2"],
                p=[0.3, 0.7]
            ),
            "monitoring_frequency": "Every 15 minutes"
        })

    return pd.DataFrame(patients)


def generate_glucose_readings(patients):
    records = []

    start_date = pd.Timestamp("2026-11-01")

    for patient in patients.itertuples():

        # Different baseline glucose patterns
        baseline = rng.normal(135, 15)
        daily_variation = rng.normal(0, 8)

        for day in range(NUM_DAYS):

            current_date = start_date + pd.Timedelta(days=day)

            for hour in range(24):

                for minute in [0, 15, 30, 45]:

                    timestamp = (
                        current_date
                        + pd.Timedelta(hours=hour, minutes=minute)
                    )

                    # Simulated daily glucose pattern
                    meal_effect = 0

                    if hour in [8, 13, 19]:
                        meal_effect = rng.normal(25, 8)

                    glucose = (
                        baseline
                        + daily_variation
                        + meal_effect
                        + rng.normal(0, 12)
                    )

                    glucose = max(40, glucose)

                    # Introduce missing readings
                    if rng.random() < 0.05:
                        continue

                    records.append({
                        "patient_id": patient.patient_id,
                        "timestamp": timestamp,
                        "glucose_mg_dl": round(glucose, 1),
                        "source": "CGM",
                        "is_injected_anomaly": False
                    })

    return pd.DataFrame(records)


def generate_lifestyle_logs(patients):
    records = []

    start_date = pd.Timestamp("2026-11-01")

    for patient in patients.itertuples():

        for day in range(NUM_DAYS):

            records.append({
                "patient_id": patient.patient_id,
                "date": start_date + pd.Timedelta(days=day),
                "meal_carbs_g": int(rng.integers(80, 250)),
                "activity_minutes": int(rng.integers(0, 90)),
                "sleep_hours": round(rng.uniform(4, 10), 1),
                "medication_taken": bool(rng.choice([True, False], p=[0.9, 0.1]))
            })

    return pd.DataFrame(records)


def main():

    patients = generate_patient_profiles()

    glucose = generate_glucose_readings(patients)

    lifestyle = generate_lifestyle_logs(patients)

    # Inject deliberately simulated anomalies
    anomaly_indices = rng.choice(
        glucose.index,
        size=20,
        replace=False
    )

    glucose.loc[
        anomaly_indices,
        "glucose_mg_dl"
    ] = rng.choice([45, 350, 380], size=20)

    glucose.loc[
        anomaly_indices,
        "is_injected_anomaly"
    ] = True

    patients.to_csv(OUTPUT_DIR / "patients.csv", index=False)

    glucose.to_csv(
        OUTPUT_DIR / "glucose_readings.csv",
        index=False
    )

    lifestyle.to_csv(
        OUTPUT_DIR / "lifestyle_logs.csv",
        index=False
    )

    print("Dataset generated successfully!")

    print(f"Patients: {len(patients)}")
    print(f"Glucose readings: {len(glucose)}")
    print(f"Lifestyle records: {len(lifestyle)}")


if __name__ == "__main__":
    main()
