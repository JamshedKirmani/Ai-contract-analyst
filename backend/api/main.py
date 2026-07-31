"""
FastAPI backend — exposes the RAG chat engine over HTTP for the React
frontend.

Session model: each browser session (one end-user conversation) gets a
UUID. The server keeps an in-memory dict of session_id -> chat_engine,
each with its own isolated ChatMemoryBuffer. This is intentionally simple
for a portfolio project — sessions are lost on server restart, which is
fine here. A production deployment would move session state to Redis or
similar so it survives restarts and scales across multiple server
instances.

The RagSystem (index + retriever + LLM) is built ONCE at startup, since
loading embeddings/models is expensive — it must not be rebuilt per
request or per session.
"""

import uuid
import json
import logging
from typing import Dict

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.chat.query_engine import RagSystem
from backend.metrics.tracker import timed_achat, _astream_chat_with_retry

logger = logging.getLogger(__name__)

# Marks the boundary between the JSON sources payload and the plain-text
# answer tokens in the streamed response body. Null bytes are used since
# they can't appear in normal text, so there's no ambiguity when the
# frontend splits on this.
SOURCES_DELIMITER = "\x00SOURCES\x00"

app = FastAPI(title="Legal RAG Chatbot API")

# Allow the local React dev server to call this API. Tighten this to the
# actual deployed frontend origin before shipping to production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Built once at startup. If OPENAI_API_KEY / GROQ_API_KEY are missing,
# this raises immediately on server start rather than failing later on
# a random request.
rag_system: RagSystem = None
sessions: Dict[str, object] = {}


@app.on_event("startup")
def startup_event():
    global rag_system
    rag_system = RagSystem()


class ChatRequest(BaseModel):
    session_id: str
    message: str


class Source(BaseModel):
    source_name: str
    page_number: int | None
    text_preview: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/sessions")
def create_session():
    """Start a new conversation session with fresh, isolated memory."""
    session_id = str(uuid.uuid4())
    sessions[session_id] = rag_system.new_session()
    return {"session_id": session_id}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    chat_engine = sessions.get(request.session_id)
    if chat_engine is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Call POST /sessions first.",
        )

    try:
        response = await timed_achat(chat_engine, request.message)
        sources = [
            Source(
                source_name=node.metadata.get("source_name", "unknown"),
                page_number=node.metadata.get("page_number"),
                text_preview=node.text[:200],
            )
            for node in response.source_nodes
        ]
        return ChatResponse(answer=str(response), sources=sources)

    except Exception as e:
        # LLM generation failed even after 3 retries (see tracker.py). Rather
        # than surface a raw 500 error, fall back to raw retrieval: the
        # retriever doesn't depend on the LLM, so it can likely still work
        # even if Groq itself is down or rate-limited. A degraded but useful
        # answer beats no answer at all.
        logger.warning(f"Chat generation failed after retries, falling back to raw retrieval: {e}")

        try:
            results = rag_system.retriever.retrieve(request.message)
        except Exception:
            # Retrieval failing too means the whole system is down, not just
            # generation — nothing left to gracefully degrade to.
            raise HTTPException(
                status_code=503,
                detail="The service is temporarily unavailable. Please try again shortly.",
            )

        fallback_sources = [
            Source(
                source_name=node.metadata.get("source_name", "unknown"),
                page_number=node.metadata.get("page_number"),
                text_preview=node.text[:300],
            )
            for node in results
        ]
        fallback_answer = (
            "I couldn't generate a full answer right now, but here are the "
            "most relevant contract sections I found for your question — "
            "please review them directly."
        )
        return ChatResponse(answer=fallback_answer, sources=fallback_sources)


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Streams the answer token-by-token instead of waiting for the full
    response. Sources are sent first (as a JSON blob wrapped in
    SOURCES_DELIMITER), since they're already known before generation
    starts — then plain-text tokens follow as they're generated.
    """
    chat_engine = sessions.get(request.session_id)
    if chat_engine is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Call POST /sessions first.",
        )

    async def event_generator():
        try:
            response = await _astream_chat_with_retry(chat_engine, request.message)
        except Exception as e:
            # Failed before any tokens were sent — safe to fully degrade,
            # same approach as the non-streaming /chat endpoint.
            logger.warning(f"Streaming chat failed to start, falling back to raw retrieval: {e}")
            try:
                results = rag_system.retriever.retrieve(request.message)
            except Exception:
                yield "The service is temporarily unavailable. Please try again shortly."
                return

            fallback_sources = [
                {
                    "source_name": node.metadata.get("source_name", "unknown"),
                    "page_number": node.metadata.get("page_number"),
                    "text_preview": node.text[:300],
                }
                for node in results
            ]
            yield SOURCES_DELIMITER + json.dumps(fallback_sources) + SOURCES_DELIMITER
            yield (
                "I couldn't generate a full answer right now, but here are the "
                "most relevant contract sections I found for your question — "
                "please review them directly."
            )
            return

        sources = [
            {
                "source_name": node.metadata.get("source_name", "unknown"),
                "page_number": node.metadata.get("page_number"),
                "text_preview": node.text[:200],
            }
            for node in response.source_nodes
        ]
        yield SOURCES_DELIMITER + json.dumps(sources) + SOURCES_DELIMITER

        async for token in response.async_response_gen():
            yield token

    return StreamingResponse(event_generator(), media_type="text/plain")