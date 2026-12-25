import os
import fitz  # PyMuPDF
import chromadb
from chromadb import EmbeddingFunction, Documents, Embeddings
from dotenv import load_dotenv
from google import genai

load_dotenv()

gemini_client = genai.Client()

class GeminiEmbeddingFunction(EmbeddingFunction):
    def __call__(self, input: Documents) -> Embeddings:
        response = gemini_client.models.embed_content(
            model="gemini-embedding-001",
            contents=list(input),
        )
        return [e.values for e in response.embeddings]

embed_fn = GeminiEmbeddingFunction()
chroma_client = chromadb.PersistentClient(path="./chroma_db")

def index_pdf(uploaded_file):
    try:
        chroma_client.delete_collection(name="study_notes")
    except Exception:
        pass

    collection = chroma_client.create_collection(
        name="study_notes",
        embedding_function=embed_fn
    )

    doc = fitz.open(uploaded_file) if isinstance(uploaded_file, str) else fitz.open(stream=uploaded_file.read(), filetype="pdf")

    documents = []
    metadatas = []
    ids = []
    chunk_id = 0

    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text").strip()
        if not text:
            continue

        chunks = [text[i:i+800] for i in range(0, len(text), 700)]
        for chunk in chunks:
            documents.append(chunk)
            metadatas.append({"page": page_num + 1})
            ids.append(f"chunk_{chunk_id}")
            chunk_id += 1

    if documents:
        collection.add(documents=documents, metadatas=metadatas, ids=ids)

    return len(documents)

def search_notes(query, n_results=3):
    collection = chroma_client.get_collection(
        name="study_notes",
        embedding_function=embed_fn
    )
    results = collection.query(query_texts=[query], n_results=n_results)

    context_blocks = []
    for text, meta in zip(results["documents"][0], results["metadatas"][0]):
        context_blocks.append(f"[Page {meta['page']}]:\n{text}")

    return "\n\n---\n\n".join(context_blocks)

def query_pdf(query, top_k=3):
    return search_notes(query, n_results=top_k)