
import sys
from pathlib import Path
#.\.venv\Scripts\Activate.ps1
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from analytics.glucose_metrics import (
    get_glucose_data,
    calculate_metrics
)

from agent.glucoloop_graph import glucoloop_graph


app = FastAPI(
    title="GlucoLoop API",
    description="AI-powered synthetic glucose monitoring prototype",
    version="1.0.0"
)


class AskRequest(BaseModel):
    patient_id: str
    question: str


@app.get("/")
def root():
    return {
        "message": "Welcome to GlucoLoop API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/patients/{patient_id}/metrics")
def patient_metrics(patient_id: str):

    try:
        df = get_glucose_data(patient_id)

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail="Patient not found or no glucose readings available."
            )

        metrics = calculate_metrics(df)

        # Convert NumPy numeric types to JSON-compatible types.
        metrics = {
            key: (
                value.item()
                if hasattr(value, "item")
                else value
            )
            for key, value in metrics.items()
        }

        return {
            "patient_id": patient_id,
            "metrics": metrics
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.post("/ask")
def ask_question(request: AskRequest):

    try:
        result = glucoloop_graph.invoke({
            "patient_id": request.patient_id,
            "question": request.question
        })

        return {
            "patient_id": result["patient_id"],
            "question": result["question"],
            "insight": result["insight"],
            "validation": result["validation"],
            "sources": result["sources"]
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to process the request."
        )
