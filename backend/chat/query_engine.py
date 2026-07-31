"""
Query engine — the query-time counterpart to ingest.py. Loads the already-
persisted vector index and nodes (no re-embedding, no re-chunking), and
builds a chat engine ready to answer questions.

Session handling: each end-user conversation needs its OWN ChatMemoryBuffer
(memory must not leak between different users' conversations). This module
provides one function per responsibility: load the shared index/retriever
once (expensive, do it once at server startup), then build a cheap
per-session chat engine on top of it for each new conversation.
"""

from typing import List
from llama_index.core import VectorStoreIndex
from llama_index.core.schema import BaseNode
from llama_index.core.chat_engine import CondensePlusContextChatEngine

from backend.vectorstore.store import load_vector_index, DEFAULT_PERSIST_DIR
from backend.ingestion.node_store import load_nodes
from backend.retrieval.hybrid_retriever import build_hybrid_retriever
from backend.memory.chat_memory import get_chat_memory
from backend.chat.engine import build_chat_engine, get_groq_llm


class RagSystem:
    """
    Holds the expensive, shared pieces (vector index, nodes, retriever,
    LLM) loaded once. Call new_session() to get a chat engine for each
    new end-user conversation, backed by its own isolated memory.
    """

    def __init__(self, persist_dir: str = DEFAULT_PERSIST_DIR):
        self.vector_index: VectorStoreIndex = load_vector_index(persist_dir)
        self.nodes: List[BaseNode] = load_nodes(f"{persist_dir}/nodes.pkl")
        self.llm = get_groq_llm()
        self.retriever = build_hybrid_retriever(self.vector_index, self.nodes, llm=self.llm)

    def new_session(self) -> CondensePlusContextChatEngine:
        """
        Returns a new chat engine instance with its own fresh, isolated
        conversation memory. Call this once per new end-user conversation
        and keep a reference to the returned engine for that session's
        subsequent turns (e.g. keyed by session_id in the API layer).
        """
        memory = get_chat_memory()
        return build_chat_engine(self.retriever, memory, llm=self.llm)
