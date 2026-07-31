"""
Chat engine — the final assembly point: combines the hybrid retriever,
conversation memory, and the Groq LLM into one queryable chat engine.

Why CondensePlusContextChatEngine (not the simpler ContextChatEngine):
A follow-up question like "what about the other party?" is meaningless to
a retriever on its own — it has no idea what "the other party" refers to
without conversation history. CondensePlusContextChatEngine first uses the
LLM to rewrite (condense) the follow-up + chat history into a standalone
question (e.g. "What are the other party's obligations under the
termination clause?"), THEN runs retrieval on that rewritten query, THEN
answers using both the retrieved chunks and the full conversation history.

This condense step is what makes hybrid retrieval and conversation memory
actually work together correctly — without it, memory would only help the
final answer's phrasing, not what gets retrieved in the first place.
"""

import os
from llama_index.core.chat_engine import CondensePlusContextChatEngine
from llama_index.core.memory import ChatMemoryBuffer
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.llms.groq import Groq

DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
    "You are a legal document assistant. Answer questions using only the "
    "provided contract excerpts. Always cite the source document name for "
    "any claim you make. If the retrieved context does not contain the "
    "answer, say so clearly instead of guessing."
)


def get_groq_llm(model_name: str = DEFAULT_GROQ_MODEL) -> Groq:
    """
    Returns a configured Groq LLM instance. Requires GROQ_API_KEY to be
    set as an environment variable.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY environment variable is not set. "
            "Set it before running queries: export GROQ_API_KEY='gsk_...'"
        )
    return Groq(model=model_name, api_key=api_key)


def build_chat_engine(
    hybrid_retriever: QueryFusionRetriever,
    memory: ChatMemoryBuffer,
    llm: Groq = None,
) -> CondensePlusContextChatEngine:
    """
    Assemble the full chat engine from its parts.

    hybrid_retriever: from backend/retrieval/hybrid_retriever.py
    memory: from backend/memory/chat_memory.py (one instance per session)
    llm: optional pre-built Groq LLM; built with defaults if not provided
    """
    if llm is None:
        llm = get_groq_llm()

    chat_engine = CondensePlusContextChatEngine.from_defaults(
        retriever=hybrid_retriever,
        llm=llm,
        memory=memory,
        system_prompt=SYSTEM_PROMPT,
    )
    return chat_engine
