"""
Ingestion script — the end-to-end orchestrator that ties every module
together: raw files in a directory -> DocumentUnits -> LlamaIndex
Documents -> chunked Nodes -> embedded + persisted vector index (+ nodes
saved separately for BM25).

Run this once per dataset/document-set. After it completes, query_engine.py
(or the FastAPI layer) can load the persisted index and nodes without
re-running any of this.

Usage:
    python -m backend.ingestion.ingest --data-dir data/contracts_dev_subset

(No OPENAI_API_KEY needed — embeddings run locally via BAAI/bge-small.
GROQ_API_KEY is still required at query time, for the chat LLM.)
"""

import argparse
import os
from typing import List

from dotenv import load_dotenv
load_dotenv()

from backend.loaders.base import DocumentUnit
from backend.loaders.pdf_loader import load_pdf
from backend.loaders.docx_loader import load_docx
from backend.loaders.txt_loader import load_txt
from backend.ingestion.converter import document_units_to_llama_documents
from backend.chunking.chunker import chunk_documents
from backend.ingestion.node_store import save_nodes
from backend.vectorstore.store import build_vector_index, DEFAULT_PERSIST_DIR

# Maps file extension -> loader function. URL ingestion is handled
# separately (it's not a local file), via load_url() called directly
# with a list of URLs rather than a directory scan.
EXTENSION_LOADERS = {
    ".pdf": load_pdf,
    ".docx": load_docx,
    ".txt": load_txt,
}


def collect_document_units(data_dir: str) -> List[DocumentUnit]:
    """
    Walk a directory, dispatch each file to the correct loader based on
    its extension, and collect all resulting DocumentUnits into one list.
    Unsupported file types are skipped with a warning rather than
    crashing the whole ingestion run.
    """
    all_units: List[DocumentUnit] = []

    for filename in sorted(os.listdir(data_dir)):
        file_path = os.path.join(data_dir, filename)
        if not os.path.isfile(file_path):
            continue

        ext = os.path.splitext(filename)[1].lower()
        loader_fn = EXTENSION_LOADERS.get(ext)

        if loader_fn is None:
            print(f"Skipping unsupported file type: {filename}")
            continue

        units = loader_fn(file_path)
        all_units.extend(units)

    return all_units


def run_ingestion(data_dir: str, persist_dir: str = DEFAULT_PERSIST_DIR) -> None:
    """
    Full ingestion pipeline: files -> DocumentUnits -> Documents -> Nodes
    -> embedded vector index (persisted to ChromaDB) + Nodes (persisted
    for BM25).
    """
    print(f"Collecting documents from {data_dir}...")
    units = collect_document_units(data_dir)
    print(f"  -> {len(units)} DocumentUnits loaded")

    print("Converting to LlamaIndex Documents...")
    documents = document_units_to_llama_documents(units)

    print("Chunking...")
    nodes = chunk_documents(documents)
    print(f"  -> {len(nodes)} chunks/nodes")

    print("Saving nodes for BM25 reuse...")
    os.makedirs(persist_dir, exist_ok=True)
    save_nodes(nodes, os.path.join(persist_dir, "nodes.pkl"))

    print("Embedding and building vector index (local BGE model, no API key needed)...")
    build_vector_index(nodes, persist_dir=persist_dir)

    print(f"Ingestion complete. Index persisted to {persist_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest documents into the RAG index.")
    parser.add_argument("--data-dir", required=True, help="Directory of PDF/DOCX/TXT files")
    parser.add_argument("--persist-dir", default=DEFAULT_PERSIST_DIR, help="Where to persist the index")
    args = parser.parse_args()

    run_ingestion(args.data_dir, args.persist_dir)
