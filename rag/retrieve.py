
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = BASE_DIR / "data" / "chroma"

embedding_function = (
    embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
)

client = chromadb.PersistentClient(path=str(CHROMA_DIR))

collection = client.get_collection(
    name="glucoloop_education",
    embedding_function=embedding_function
)


def retrieve_knowledge(question, top_k=3):

    results = collection.query(
        query_texts=[question],
        n_results=top_k
    )

    retrieved = []

    for document, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        retrieved.append({
            "content": document,
            "source": metadata["source"],
            "filename": metadata["filename"],
            "distance": round(distance, 4)
        })

    return retrieved


if __name__ == "__main__":

    question = "What does time in range mean in glucose monitoring?"

    results = retrieve_knowledge(question)

    for result in results:
        print("\nDOCUMENT:", result["filename"])
        print("DISTANCE:", result["distance"])
        print("CONTENT:", result["content"])
        print("SOURCE:", result["source"])
