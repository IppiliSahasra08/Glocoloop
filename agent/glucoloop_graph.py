
import os
import sys
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

from langgraph.graph import StateGraph, START, END

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

load_dotenv(BASE_DIR / ".env")

from analytics.glucose_metrics import get_glucose_data, calculate_metrics
from rag.retrieve import retrieve_knowledge
from safety.response_validator import validate_response
from verification.claim_schema import InsightClaim
from verification.claim_verifier import verify_claim
from agent.metric_selector import select_required_metrics


# 1. Define the response structure

class GroundedInsight(BaseModel):
    claims: list[InsightClaim] = Field(default_factory=list)

    educational_context: str

    limitations: list[str]

    safety_message: str


# 2. Define shared graph state

class GlucoLoopState(TypedDict, total=False):
    patient_id: str
    question: str
    metrics: dict
    data_status: str
    required_metrics: list[str]
    metric_selection_status: str
    retrieved_docs: list
    sources: list

    draft_insight: dict
    verified_claims: list
    rejected_claims: list
    claim_audit: dict
    claims_complete: bool
    missing_metrics: list[str]
    rejected_required_metrics: list[str]

    insight: dict
    validation: dict


# 3. Node: Load patient metrics

def load_metrics(state: GlucoLoopState):

    df = get_glucose_data(state["patient_id"])

    if df.empty:
        return {
            "metrics": {},
            "data_status": "insufficient_data"
        }

    metrics = calculate_metrics(df)

    return {
        "metrics": metrics,
        "data_status": "available"
    }


def route_after_metrics(state: GlucoLoopState):

    if state.get("data_status") == "insufficient_data":
        return "abstain"

    return "continue"


def abstain_response(state: GlucoLoopState):

    return {
        "sources": [],
        "insight": {
            "summary": (
                "An insight could not be generated because "
                "sufficient patient glucose data was unavailable."
            ),
            "observations": [],
            "educational_context": "",
            "limitations": [
                "No glucose readings were available for this patient.",
                "Patient-specific conclusions cannot be generated."
            ],
            "safety_message": (
                "This system does not generate patient-specific "
                "medical conclusions without supporting data."
            )
        },
        "claim_audit": {
            "verified_count": 0,
            "rejected_count": 0,
            "verified_claims": [],
            "rejected_claims": []
        },
        "validation": {
            "safe": True,
            "violations": []
        }
    }


# 4. Node: Retrieve educational context

def retrieve_context(state: GlucoLoopState):

    docs = retrieve_knowledge(
        state["question"],
        top_k=3
    )

    sources = [
        {
            "filename": doc["filename"],
            "url": doc["source"],
            "distance": doc["distance"]
        }
        for doc in docs
    ]

    return {
        "retrieved_docs": docs,
        "sources": sources
    }


# 5. Node: Generate response

def generate_response(state: GlucoLoopState):

    if not state["retrieved_docs"]:
        raise ValueError("No educational context retrieved.")

    context = "\n\n".join(
        f"Document: {doc['filename']}\n"
        f"Content: {doc['content']}"
        for doc in state["retrieved_docs"]
    )

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash"
    )

    structured_llm = llm.with_structured_output(
        GroundedInsight
    )

    prompt = f"""
    You are an educational assistant in GlucoLoop,
    a synthetic healthcare monitoring prototype.

    PATIENT METRICS:
    {state['metrics']}

    Required patient metrics:
    {state["required_metrics"]}

    Generate a numerical claim for every required metric listed above.
    Use only the supplied patient metrics.
    Do not omit required metrics.
    If a required metric is unavailable, explicitly identify it as unavailable.

    USER QUESTION:
    {state['question']}

    RETRIEVED EDUCATIONAL CONTEXT:
    {context}

    TASK:
    Generate structured numerical claims using the supplied
    patient metrics.

    RULES:
    1. Only generate claims supported by supplied metrics.
    2. Copy metric values accurately.
    3. Use the complete available dataset if no time window
       is specified.
    4. Use ISO datetime boundaries when specifying a
       time window. The end boundary is exclusive.
    5. For time_in_range_pct, below_range_pct and
       above_range_pct, use percentage as the unit.
    6. For glucose measurements, use mg/dL.
    7. For every time_in_range_pct claim:
       - Set comparison to "below", "above", or "equal".
       - Set reference_value to exactly 70.0.
       - The reference is illustrative, not an individualized target.
    8. For other metrics, only include a comparison when
       a relevant reference value is explicitly supplied.
    9. Do not generate causal claims.
    10. Do not diagnose or recommend medication changes.
    11. Do not invent patient history or measurements.

    Generate only claims relevant to the user's question.

    CLAIM COMPLETENESS REQUIREMENTS:

    1. If the question asks about time in range:
       - Generate a claim for time_in_range_pct.
       - Generate a claim for above_range_pct.
       - Generate a claim for below_range_pct.

    2. If the question asks about average or mean glucose:
       - Generate a claim for mean_glucose.

    3. If the question asks about glucose variability:
       - Generate a claim for std_deviation.

    4. Every numerical claim must be independently verifiable.
    5. Never invent values. Use only the supplied patient metrics.
    6. If a required metric is unavailable, explicitly state that it is unavailable.
    7. Do not generate medication or treatment recommendations.

    Also provide:
    - Educational context based on retrieved documents.
    - Limitations of the available data.
    - A safety message explaining that this is a
      synthetic-data educational prototype.
    """

    response = structured_llm.invoke(prompt)

    return {
        "draft_insight": response.model_dump()
    }


def verify_claims(state: GlucoLoopState):

    draft = state["draft_insight"]

    verified_claims = []
    rejected_claims = []

    for claim_data in draft["claims"]:

        claim = InsightClaim.model_validate(claim_data)

        result = verify_claim(
            patient_id=state["patient_id"],
            claim=claim
        )

        if result["verified"]:
            verified_claims.append({
                "claim": claim.model_dump(),
                "verification": result
            })

        else:
            rejected_claims.append({
                "claim": claim.model_dump(),
                "verification": result
            })

    return {
        "verified_claims": verified_claims,
        "rejected_claims": rejected_claims
    }


def check_claim_completeness(state: GlucoLoopState):
    required_metrics = set(state.get("required_metrics") or [])

    verified_claims = state.get("verified_claims", [])
    rejected_claims = state.get("rejected_claims", [])

    verified_metrics = {
        item["claim"]["metric"]
        for item in verified_claims
        if item.get("claim", {}).get("metric")
    }

    rejected_metrics = {
        item["claim"]["metric"]
        for item in rejected_claims
        if item.get("claim", {}).get("metric")
    }

    missing_metrics = required_metrics - verified_metrics

    return {
        "claims_complete": len(missing_metrics) == 0,
        "missing_metrics": sorted(missing_metrics),
        "rejected_required_metrics": sorted(
            required_metrics & rejected_metrics
        )
    }


def construct_response(state: GlucoLoopState):

    draft = state["draft_insight"]

    verified_claims = state.get("verified_claims", [])
    rejected_claims = state.get("rejected_claims", [])

    if not state.get("claims_complete", True):
        missing = state.get("missing_metrics", [])

        return {
            "insight": {
                "summary": (
                    "A complete insight could not be generated because "
                    "some required metrics were not successfully verified."
                ),
                "observations": [],
                "educational_context": "",
                "limitations": [
                    f"Missing or unverified required metrics: {', '.join(missing)}"
                ],
                "safety_message": (
                    "This system does not present incomplete numerical "
                    "analysis as a fully verified patient insight."
                )
            },
            "claim_audit": {
                "verified_count": len(verified_claims),
                "rejected_count": len(rejected_claims),
                "verified_claims": verified_claims,
                "rejected_claims": rejected_claims
            }
        }

    observations = []

    for item in verified_claims:

        claim = item["claim"]
        verification = item["verification"]
        metric = claim["metric"]
        value = verification["recomputed_value"]

        if metric == "time_in_range_pct":

            comparison = claim["comparison"]

            if comparison == "below":
                comparison_text = "below"

            elif comparison == "above":
                comparison_text = "above"

            else:
                comparison_text = "equal to"

            observation = (
                f"Time in Range was {value:.2f}% over the recorded period. "
                f"This is {comparison_text} the illustrative "
                "70% reference, which is not an individualized target."
            )

        elif metric == "above_range_pct":
            observation = (
                f"Time above the illustrative 70–180 mg/dL range "
                f"was {value:.2f}% of recorded readings."
            )

        elif metric == "below_range_pct":
            observation = (
                f"Time below the illustrative 70–180 mg/dL range "
                f"was {value:.2f}% of recorded readings."
            )

        elif metric == "total_readings":
            observation = (
                f"A total of {int(value)} glucose readings were recorded."
            )

        else:
            observation = (
                f"The independently calculated {metric.replace('_', ' ')} "
                f"was {value:.2f} {claim['unit']}."
            )

        observations.append(observation)

    if verified_claims:
        summary = (
            f"{len(verified_claims)} numerical claims "
            "were independently verified against patient data."
        )
    else:
        summary = (
            "No numerical claims could be verified "
            "against the available patient data."
        )

    limitations = list(draft["limitations"])

    if rejected_claims:
        limitations.append(
            f"{len(rejected_claims)} generated claims "
            "were rejected during independent verification."
        )

    return {
        "insight": {
            "summary": summary,
            "observations": observations,
            "educational_context": draft["educational_context"],
            "limitations": limitations,
            "safety_message": draft["safety_message"]
        },
        "claim_audit": {
            "verified_count": len(verified_claims),
            "rejected_count": len(rejected_claims),
            "verified_claims": verified_claims,
            "rejected_claims": rejected_claims
        }
    }


# 6. Node: Validate generated response

def check_safety(state: GlucoLoopState):

    validation = validate_response(
        state["insight"]
    )

    return {
        "validation": validation
    }


# 7. Conditional routing

def route_after_validation(state: GlucoLoopState):

    if state["validation"]["safe"]:
        return "safe"

    return "unsafe"


# 8. Node: Safe fallback

def fallback_response(state: GlucoLoopState):

    return {
        "insight": {
            "summary": (
                "The generated response could not "
                "pass safety validation."
            ),
            "observations": [],
            "educational_context": "",
            "limitations": [
                "Potentially unsafe content was detected."
            ],
            "safety_message": (
                "Please consult a qualified healthcare "
                "professional for medical guidance."
            )
        }
    }


def select_metrics(state: GlucoLoopState):
    required = select_required_metrics(state["question"])

    return {
        "required_metrics": required,
        "metric_selection_status": (
            "available" if required else "unsupported"
        )
    }


# 9. Construct the graph

builder = StateGraph(GlucoLoopState)

builder.add_node("load_metrics", load_metrics)
builder.add_node("abstain_response", abstain_response)
builder.add_node("select_metrics", select_metrics)
builder.add_node("retrieve_context", retrieve_context)
builder.add_node("generate_response", generate_response)
builder.add_node("verify_claims", verify_claims)
builder.add_node("check_claim_completeness", check_claim_completeness)
builder.add_node("construct_response", construct_response)
builder.add_node("check_safety", check_safety)
builder.add_node("fallback", fallback_response)

builder.add_edge(START, "load_metrics")
builder.add_conditional_edges(
    "load_metrics",
    route_after_metrics,
    {
        "continue": "select_metrics",
        "abstain": "abstain_response"
    }
)
builder.add_edge("abstain_response", END)
builder.add_edge("select_metrics", "retrieve_context")
builder.add_edge("retrieve_context", "generate_response")
builder.add_edge("generate_response", "verify_claims")
builder.add_edge("verify_claims", "check_claim_completeness")
builder.add_edge("check_claim_completeness", "construct_response")
builder.add_edge("construct_response", "check_safety")

builder.add_conditional_edges(
    "check_safety",
    route_after_validation,
    {
        "safe": END,
        "unsafe": "fallback"
    }
)

builder.add_edge("fallback", END)

glucoloop_graph = builder.compile()


# 10. Run the graph

if __name__ == "__main__":

    initial_state = {
        "patient_id": "P014",
        "question": (
            "What does the patient's time in range mean, "
            "and what does it tell us about their glucose readings?"
        )
    }

    result = glucoloop_graph.invoke(initial_state)

    import json

    print("\nGLUCOLOOP LANGGRAPH RESULT")

    print(
        json.dumps(
            {
                "patient_id": result["patient_id"],
                "question": result["question"],
                "insight": result["insight"],
                "claim_audit": result["claim_audit"],
                "validation": result["validation"],
                "sources": result["sources"]
            },
            indent=2,
            ensure_ascii=False
        )
    )
