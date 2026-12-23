
import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "data" / "glucoloop.db"


# Define the expected LLM response
class PatientInsight(BaseModel):
    summary: str = Field(
        description="A concise summary of the supplied glucose metrics."
    )

    observations: list[str] = Field(
        description="Factual observations based only on the supplied data."
    )

    limitations: list[str] = Field(
        description="Important limitations of the available data."
    )

    safety_message: str = Field(
        description="A reminder that this is an educational prototype, not medical advice."
    )


def get_patient_metrics(patient_id):

    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            """
            SELECT glucose_mg_dl
            FROM glucose_readings
            WHERE patient_id = ?
            """,
            conn,
            params=(patient_id,)
        )

    if df.empty:
        raise ValueError("Patient not found or no glucose readings available.")

    glucose = df["glucose_mg_dl"].dropna()

    metrics = {
        "patient_id": patient_id,
        "mean_glucose": round(glucose.mean(), 2),
        "median_glucose": round(glucose.median(), 2),
        "time_in_range_pct": round(
            glucose.between(70, 180).mean() * 100, 2
        ),
        "below_range_pct": round(
            (glucose < 70).mean() * 100, 2
        ),
        "above_range_pct": round(
            (glucose > 180).mean() * 100, 2
        ),
        "total_readings": len(glucose)
    }

    return metrics


def generate_insight(metrics):

    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is missing from your .env file.")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0
    )

    structured_llm = llm.with_structured_output(PatientInsight)

    prompt = f"""
    You are an assistant in an educational healthcare monitoring prototype.

    Explain the following synthetic glucose monitoring metrics.

    DATA:
    {metrics}

    INSTRUCTIONS:
    1. Only report observations supported by the supplied data.
    2. Do not invent readings or patient history.
    3. Do not diagnose any medical condition.
    4. Do not recommend medication or dosage changes.
    5. Do not claim that a metric establishes whether a patient is healthy.
    6. Explain that glucose targets can vary between individuals.
    7. Mention limitations where appropriate.
    8. Keep the language understandable to a non-technical reader.
    """

    response = structured_llm.invoke(prompt)

    return response


if __name__ == "__main__":

    patient_id = "P014"

    metrics = get_patient_metrics(patient_id)

    print("\nPATIENT METRICS")
    print(metrics)

    insight = generate_insight(metrics)

    print("\nGENERATED PATIENT INSIGHT")
    print(insight.model_dump_json(indent=2))
