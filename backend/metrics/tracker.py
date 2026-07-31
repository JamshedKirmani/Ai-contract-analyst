"""
Metrics module — logs per-query latency and retrieval stats to a JSONL
file, so quality/latency can be reviewed later (e.g. for the case study,
or to tune chunk_size/top_k against real numbers instead of guessing).

Honest limitation: CondensePlusContextChatEngine.chat() runs condense ->
retrieve -> generate as one internal call, so this wrapper can only time
the whole round-trip, not each sub-step individually. Splitting that out
would mean hooking into LlamaIndex's callback/instrumentation system
(llama_index.core.callbacks) — worth doing once the pipeline is stable
enough to be worth that extra precision (again, "build first, measure,
then tune").
"""

import time
import json
import os
import logging
from datetime import datetime, timezone
from tenacity import retry, stop_after_attempt, wait_exponential, before_sleep_log

logger = logging.getLogger(__name__)

DEFAULT_LOG_PATH = "./metrics/query_log.jsonl"


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,  # after 3 failed attempts, raise the real error (caller decides what to do)
)
async def _achat_with_retry(chat_engine, message: str):
    """
    Retries chat_engine.achat() up to 3 times with exponential backoff
    (1s, then 2s, then 4s wait between attempts) if the Groq API call
    fails — e.g. a transient network blip or a rate-limit response.
    A single failed request shouldn't crash the whole chat turn if the
    very next attempt would likely succeed.
    """
    return await chat_engine.achat(message)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
async def _astream_chat_with_retry(chat_engine, message: str):
    """
    Retries only the START of a streamed response (getting source_nodes
    and the token generator ready). Once tokens have actually started
    streaming to the client, a mid-stream failure can't be retried —
    some output may already be visible, so "starting over" would be
    confusing. This is a real, known tradeoff of combining retries with
    streaming; the honest fix would be idempotent partial-response
    handling on the frontend, which is out of scope here.
    """
    return await chat_engine.astream_chat(message)


def timed_chat(chat_engine, message: str, log_path: str = DEFAULT_LOG_PATH):
    """
    Runs chat_engine.chat(message), timing the full round-trip, and
    appends a metrics record to the JSONL log. Returns the chat engine's
    response unchanged, so this wraps transparently around existing calls.
    """
    start = time.perf_counter()
    response = chat_engine.chat(message)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query": message,
        "total_latency_ms": elapsed_ms,
        "num_sources_returned": len(response.source_nodes),
        "source_names": [
            n.metadata.get("source_name", "unknown") for n in response.source_nodes
        ],
    }

    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return response


async def timed_achat(chat_engine, message: str, log_path: str = DEFAULT_LOG_PATH):
    """
    Async counterpart to timed_chat — uses chat_engine.achat(), which
    enables true parallel BM25+vector retrieval (see hybrid_retriever.py's
    use_async=True). The sync .chat() path can never actually run the two
    retrievers concurrently, no matter how use_async is set — only the
    async path does.
    """
    start = time.perf_counter()
    response = await _achat_with_retry(chat_engine, message)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query": message,
        "total_latency_ms": elapsed_ms,
        "num_sources_returned": len(response.source_nodes),
        "source_names": [
            n.metadata.get("source_name", "unknown") for n in response.source_nodes
        ],
    }

    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return response