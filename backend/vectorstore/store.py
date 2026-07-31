"""
Vector store module — persists chunked Nodes into ChromaDB and builds a
LlamaIndex VectorStoreIndex on top of it.

ChromaDB was chosen for Projects 1-2 (migrating to Qdrant in Project 4 to
demonstrate scalability awareness — see portfolio plan). It's used here
via a persistent client so embeddings survive across script runs and
don't need to be recomputed every time (recomputing = wasted OpenAI API
cost + time).
"""

from typing import List
import chromadb
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.schema import BaseNode
from llama_index.vector_stores.chroma import ChromaVectorStore

from backend.embeddings.embed_config import get_embed_model

DEFAULT_PERSIST_DIR = "./chroma_db"
DEFAULT_COLLECTION_NAME = "legal_contracts"


def build_vector_index(
    nodes: List[BaseNode],
    persist_dir: str = DEFAULT_PERSIST_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> VectorStoreIndex:
    """
    Embed and persist a list of Nodes into ChromaDB, returning a queryable
    VectorStoreIndex. Uses a persistent client so this only needs to run
    once per dataset — subsequent runs should use load_vector_index().
    """
    chroma_client = chromadb.PersistentClient(path=persist_dir)
    chroma_collection = chroma_client.get_or_create_collection(collection_name)

    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex(
        nodes,
        storage_context=storage_context,
        embed_model=get_embed_model(),
    )
    return index


def load_vector_index(
    persist_dir: str = DEFAULT_PERSIST_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> VectorStoreIndex:
    """
    Load an already-embedded index from disk, without recomputing
    embeddings. Use this for querying after ingestion has already run.
    """
    chroma_client = chromadb.PersistentClient(path=persist_dir)
    chroma_collection = chroma_client.get_or_create_collection(collection_name)

    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
        embed_model=get_embed_model(),
    )
    return index
