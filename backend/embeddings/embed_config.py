"""
Embeddings configuration — BAAI/bge-small-en-v1.5, running locally via
HuggingFace (no API key, no cost).

Switched from OpenAI text-embedding-3-small (the original plan) because
it requires paid API credit. BGE was already flagged as an alternative
in the portfolio's technical decisions, so this isn't an improvised
fallback — it's the planned backup, now in use.

Tradeoffs vs OpenAI's hosted embeddings:
- Free, runs on your own machine, no internet dependency after the first
  download (the model weights, ~130MB, are cached locally after first use).
- Slower per-document on CPU than a hosted API call, especially at scale —
  fine for a 25-contract dev subset, worth re-benchmarking before scaling
  to the full 510-contract dataset.
- Slightly different embedding space/dimension than OpenAI's model — this
  is why the model is centralized in one place (this file): if you later
  want to switch back to OpenAI (or to Cohere), only this file changes,
  nothing downstream needs to know which embedding model is in use.
"""

from llama_index.embeddings.huggingface import HuggingFaceEmbedding

DEFAULT_EMBED_MODEL = "BAAI/bge-small-en-v1.5"


def get_embed_model(model_name: str = DEFAULT_EMBED_MODEL) -> HuggingFaceEmbedding:
    """
    Returns a configured local HuggingFaceEmbedding instance.
    First call downloads the model weights (~130MB) and caches them
    locally (~/.cache/huggingface) — subsequent calls are instant.
    """
    return HuggingFaceEmbedding(model_name=model_name)
