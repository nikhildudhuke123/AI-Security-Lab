from pathlib import Path
import os

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Paths and configuration
PROJECT_ROOT = Path(__file__).resolve().parents[4]
RAG_ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS_DIR = RAG_ROOT / "documents"
DB_DIR = RAG_ROOT / "storage"

load_dotenv(PROJECT_ROOT / ".env")

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

MODEL = "gemini-embedding-001"

# Persistent ChromaDB storage
chroma = chromadb.PersistentClient(path=str(DB_DIR))

collection = chroma.get_or_create_collection(
    name="securebank_documents",
    metadata={"hnsw:space": "cosine"}
)


def chunk_text(text, chunk_size=500):
    """Split text into chunks without cutting words."""
    words = text.split()
    chunks = []
    current = []

    for word in words:
        current.append(word)

        if len(" ".join(current)) >= chunk_size:
            chunks.append(" ".join(current))
            current = []

    if current:
        chunks.append(" ".join(current))

    return chunks


def main():
    documents = []
    metadatas = []
    ids = []

    for file_path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        text = file_path.read_text(encoding="utf-8")
        chunks = chunk_text(text)

        for index, chunk in enumerate(chunks):
            documents.append(chunk)
            metadatas.append({
                "source": file_path.name,
                "chunk_index": index
            })
            ids.append(f"{file_path.stem}-{index}")

    if not documents:
        print("No documents found.")
        return

    # Generate document embeddings
    result = client.models.embed_content(
        model=MODEL,
        contents=documents,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT"
        )
    )

    embeddings = [
        item.values for item in result.embeddings
    ]

    # Upsert allows safe re-running without duplicate IDs
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print("Document ingestion successful.")
    print(f"Documents processed: {len(set(m['source'] for m in metadatas))}")
    print(f"Chunks stored: {len(documents)}")
    print(f"Embedding dimensions: {len(embeddings[0])}")
    print(f"ChromaDB location: {DB_DIR}")


if __name__ == "__main__":
    main()
