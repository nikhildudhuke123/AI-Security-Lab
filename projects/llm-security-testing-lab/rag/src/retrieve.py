from pathlib import Path
import os

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

PROJECT_ROOT = Path(__file__).resolve().parents[4]
RAG_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

db = chromadb.PersistentClient(
    path=str(RAG_ROOT / "storage")
)

collection = db.get_collection("securebank_documents")

def search_documents(question, top_k=3):
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY"
        )
    )

    query_embedding = result.embeddings[0].values

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count())
    )

    for i, document in enumerate(results["documents"][0]):
        print(f"\n--- Result {i+1} ---")
        print("Source:", results["metadatas"][0][i]["source"])
        print("Distance:", results["distances"][0][i])
        print("Content:", document)


if __name__ == "__main__":
    question = input("Enter your question: ")
    search_documents(question)
