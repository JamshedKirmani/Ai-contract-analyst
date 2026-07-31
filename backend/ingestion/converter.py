"""
Converts our own DocumentUnit objects (from backend/loaders/) into
LlamaIndex's Document objects.

Why this conversion layer exists:
Our loaders (PDF/DOCX/TXT/URL) all return List[DocumentUnit] — a format we
designed ourselves, independent of any framework. LlamaIndex's chunking,
indexing, and retrieval components only understand its own `Document` type.
This module is the bridge between "our data model" and "LlamaIndex's data
model" — it's the only place in the codebase that needs to know about both.

Metadata mapping:
DocumentUnit.source_name -> Document.metadata["source_name"]
DocumentUnit.page_number -> Document.metadata["page_number"]
DocumentUnit.source_type -> Document.metadata["source_type"]

This metadata survives chunking (LlamaIndex propagates parent Document
metadata to every child Node/chunk automatically), so every chunk retrieved
later still carries citation info back to the exact source + page.
"""

from typing import List
from llama_index.core import Document

from backend.loaders.base import DocumentUnit


def document_units_to_llama_documents(units: List[DocumentUnit]) -> List[Document]:
    """
    Convert a list of our DocumentUnit objects into LlamaIndex Document
    objects, carrying over citation metadata.
    """
    documents: List[Document] = []
    for unit in units:
        doc = Document(
            text=unit.text,
            metadata={
                "source_name": unit.source_name,
                "page_number": unit.page_number,
                "source_type": unit.source_type,
            },
        )
        documents.append(doc)
    return documents
