
import re
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "rag" / "knowledge_base"
CHROMA_DIR = BASE_DIR / "data" / "chroma"

COLLECTION_NAME = "glucoloop_education"



def split_text(text, chunk_size=900):

    paragraphs = [
        p.strip()
        for p in text.split("\n\n")
        if p.strip()
    ]

    chunks = []
    current = ""

    for paragraph in paragraphs:

        if len(paragraph) > chunk_size:
            if current:
                chunks.append(current)
                current = ""

            words = paragraph.split()
            piece = ""

            for word in words:
                if len(piece) + len(word) + 1 > chunk_size:
                    chunks.append(piece.strip())
                    piece = word
                else:
                    piece += " " + word

            if piece.strip():
                current = piece.strip()

        elif len(current) + len(paragraph) + 2 <= chunk_size:
            current += "\n\n" + paragraph if current else paragraph

        else:
            chunks.append(current)
            current = paragraph

    if current:
        chunks.append(current)

    return chunks



def build_knowledge_base():

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    embedding_function = (
        embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    )

    # Rebuild collection to avoid duplicate documents on reruns.
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function
    )

    documents = []
    metadatas = []
    ids = []

    for file_path in DOCS_DIR.glob("*.md"):

        text = file_path.read_text(encoding="utf-8")
        chunks = split_text(text)

        source_match = re.search(
            r"Sources?:\s*\n([\s\S]*)",
            text
        )

        source_url = (
            source_match.group(1).strip().replace("\n", " ")
            if source_match
            else "Unknown"
        )

        for index, chunk in enumerate(chunks):

            documents.append(chunk)

            metadatas.append({
                "filename": file_path.name,
                "source": source_url,
                "chunk": index
            })

            ids.append(f"{file_path.stem}_{index}")

    if not documents:
        raise ValueError("No knowledge documents found.")

    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )

    print("Knowledge base created successfully.")
    print("Collection:", COLLECTION_NAME)
    print("Documents/chunks:", collection.count())


if __name__ == "__main__":
    build_knowledge_base()
