
import sys
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from analytics.glucose_metrics import (
    get_glucose_data,
    calculate_metrics
)
from agent.glucoloop_graph import glucoloop_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GlucoLoop API",
    description="Verifiable AI-powered synthetic glucose monitoring prototype",
    version="1.1.0"
)


class AskRequest(BaseModel):
    patient_id: str = Field(min_length=1)
    question: str = Field(min_length=3, max_length=1000)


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

    except Exception:
        logger.exception("Failed to retrieve patient metrics")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve patient metrics."
        )


@app.post("/ask")
def ask_question(request: AskRequest):

    try:
        result = glucoloop_graph.invoke({
            "patient_id": request.patient_id,
            "question": request.question
        })

        return {
            "patient_id": result.get("patient_id"),
            "question": result.get("question"),
            "insight": result.get("insight"),
            "claim_audit": result.get("claim_audit", {}),
            "validation": result.get("validation", {}),
            "sources": result.get("sources", []),
            "required_metrics": result.get("required_metrics", []),
            "claims_complete": result.get("claims_complete", False),
            "missing_metrics": result.get("missing_metrics", [])
        }

    except Exception:
        logger.exception("Failed to process GlucoLoop question")
        raise HTTPException(
            status_code=500,
            detail="Unable to process the request."
        )
