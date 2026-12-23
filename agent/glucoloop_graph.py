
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

from llm.insight_generator import get_patient_metrics
from rag.retrieve import retrieve_knowledge
from safety.response_validator import validate_response


# 1. Define the response structure

class GroundedInsight(BaseModel):
    summary: str
    observations: list[str]
    educational_context: str
    limitations: list[str]
    safety_message: str


# 2. Define shared graph state

class GlucoLoopState(TypedDict, total=False):
    patient_id: str
    question: str
    metrics: dict
    retrieved_docs: list
    sources: list
    insight: dict
    validation: dict


# 3. Node: Load patient metrics

def load_metrics(state: GlucoLoopState):

    metrics = get_patient_metrics(state["patient_id"])

    return {
        "metrics": metrics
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

    USER QUESTION:
    {state['question']}

    RETRIEVED EDUCATIONAL CONTEXT:
    {context}

    INSTRUCTIONS:
    1. Explain the supplied metrics clearly.
    2. Use only supplied metrics for patient-specific claims.
    3. Use retrieved documents for educational explanations.
    4. Do not invent patient history or measurements.
    5. Do not diagnose medical conditions.
    6. Do not recommend medication or dosage changes.
    7. Do not present general reference ranges as
       individualized targets.
    8. Acknowledge missing information.
    9. Clearly state that the data is synthetic.
    """

    response = structured_llm.invoke(prompt)

    return {
        "insight": response.model_dump()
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


# 9. Construct the graph

builder = StateGraph(GlucoLoopState)

builder.add_node("load_metrics", load_metrics)
builder.add_node("retrieve_context", retrieve_context)
builder.add_node("generate_response", generate_response)
builder.add_node("check_safety", check_safety)
builder.add_node("fallback", fallback_response)

builder.add_edge(START, "load_metrics")
builder.add_edge("load_metrics", "retrieve_context")
builder.add_edge("retrieve_context", "generate_response")
builder.add_edge("generate_response", "check_safety")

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
                "validation": result["validation"],
                "sources": result["sources"]
            },
            indent=2,
            ensure_ascii=False
        )
    )
