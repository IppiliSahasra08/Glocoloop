
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

from llm.insight_generator import get_patient_metrics
from rag.retrieve import retrieve_knowledge

from safety.response_validator import validate_response


# Define the response structure
class GroundedInsight(BaseModel):

    summary: str = Field(
        description="A concise summary of the supplied patient metrics."
    )

    observations: list[str] = Field(
        description="Observations supported by the supplied metrics."
    )

    educational_context: str = Field(
        description="Relevant educational information from the retrieved documents."
    )

    limitations: list[str] = Field(
        description="Limitations and missing context."
    )

    safety_message: str = Field(
        description="A safety disclaimer."
    )


def generate_grounded_insight(patient_id, question):

    # 1. Get numerical patient metrics
    metrics = get_patient_metrics(patient_id)

    # 2. Retrieve relevant educational information
    retrieved_docs = retrieve_knowledge(question, top_k=3)

    if not retrieved_docs:
        raise ValueError("No relevant educational context was retrieved.")

    context = "\n\n".join(
        f"""
        Document: {doc['filename']}
        Content:
        {doc['content']}
        """
        for doc in retrieved_docs
    )

    # 3. Initialize Gemini
    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is missing.")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash"
    )

    structured_llm = llm.with_structured_output(GroundedInsight)

    # 4. Construct the grounded prompt
    prompt = f"""
    You are an educational assistant in a synthetic healthcare
    monitoring prototype called GlucoLoop.

    PATIENT METRICS:
    {metrics}

    USER QUESTION:
    {question}

    RETRIEVED EDUCATIONAL CONTEXT:
    {context}

    INSTRUCTIONS:

    1. Explain the metrics using understandable language.
    2. Use only the supplied patient metrics for patient-specific claims.
    3. Use the retrieved documents for general educational explanations.
    4. Do not invent patient history, measurements or events.
    5. Do not diagnose medical conditions.
    6. Do not recommend medication or dosage changes.
    7. Do not present general reference ranges as individualized targets.
    8. If the retrieved context does not answer the question,
       clearly acknowledge that limitation.
    9. Do not claim that the retrieved documents establish a diagnosis.
    10. Explain that this is a prototype using synthetic data.
    """

    # 5. Generate structured response
    response = structured_llm.invoke(prompt)

    insight = response.model_dump()
    validation = validate_response(insight)

    if not validation["safe"]:
        insight = {
            "summary": "The generated response could not pass safety validation.",
            "observations": [],
            "educational_context": "",
            "limitations": [
                "The response contained potentially unsafe content."
            ],
            "safety_message": (
                "Please consult a qualified healthcare professional."
            )
        }

    # Sources come from retrieved documents, not from the LLM.
    sources = [
        {
            "filename": doc["filename"],
            "url": doc["source"],
            "distance": doc["distance"]
        }
        for doc in retrieved_docs
    ]

    return {
        "patient_id": patient_id,
        "question": question,
        "insight": insight,
        "validation": validation,
        "sources": sources
    }


if __name__ == "__main__":

    patient_id = "P014"

    question = (
        "What does the patient's time in range mean, "
        "and what does it tell us about their glucose readings?"
    )

    result = generate_grounded_insight(patient_id, question)

    import json

    print("\nGROUNDED PATIENT INSIGHT")
    print(json.dumps(result, indent=2, ensure_ascii=False))
