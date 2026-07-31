# Project 2 — Legal Contract RAG (Hybrid Search + Conversation Memory)

Part of a 6-project RAG portfolio series. Intermediate-level project:
domain-specific (legal contracts) multi-document RAG with hybrid search
(vector + BM25 via Reciprocal Rank Fusion) and conversation memory.

## Status: Backend + frontend code complete, pending local test with API keys

- [x] Loaders (PDF/DOCX/TXT/URL) — reused from Project 1
- [x] Document -> LlamaIndex conversion (citation metadata preserved)
- [x] Chunking (LlamaIndex SentenceSplitter)
- [x] CUAD dataset (510 real legal contracts, 25-contract dev subset)
- [x] Embeddings (OpenAI text-embedding-3-small) + ChromaDB vector store
- [x] Hybrid retrieval (BM25 + vector, combined via Reciprocal Rank Fusion)
- [x] Conversation memory (ChatMemoryBuffer)
- [x] Chat engine (CondensePlusContextChatEngine + Groq LLaMA 3.3-70b)
- [x] FastAPI backend (session-based, per-conversation isolated memory)
- [x] Metrics logging (per-query latency, sources returned)
- [x] React + Tailwind frontend ("Statute" — citation-tab signature UI)
- [ ] End-to-end local test with real API keys
- [ ] Retrieval quality evaluation (accuracy metric)
- [ ] Case study write-up with real numbers

## Architecture

See the architecture diagram shared in conversation. Summary: raw files
(or a live-fetched URL) go through source-specific loaders into a common
`DocumentUnit` format, get converted to LlamaIndex `Document`s, chunked
into `Node`s, embedded and persisted to ChromaDB. At query time, a hybrid
retriever (BM25 + vector, fused via RRF) pulls relevant chunks, a
condense step rewrites follow-up questions using conversation memory,
and Groq's LLaMA 3.3-70b generates the final answer, cited back to the
exact source document (and page, where applicable).

## Why these technical choices

- **LlamaIndex over raw pipeline**: Project 1 demonstrated the raw
  mechanics (chunking, embedding, retrieval) without a framework — this
  project builds on that understanding using LlamaIndex for production
  speed, since the fundamentals no longer need re-proving.
- **CUAD dataset**: real SEC-filed contracts (Atticus Project), not
  synthetic sample docs — a credibility signal for client-facing demos.
- **Reciprocal Rank Fusion**: combines BM25 and vector search rankings
  without needing to normalize incompatible score scales.
- **ChatMemoryBuffer over summarized memory**: intermediate-scope project
  doesn't yet need the complexity of conversation summarization — that's
  reserved for later, higher-scale projects in the series.

## Known limitations (honest, for the case study)

- Per-query latency is measured end-to-end only (condense + retrieve +
  generate combined) — splitting into sub-step latency would require
  LlamaIndex's callback/instrumentation hooks, not yet implemented.
- Retrieval accuracy has not yet been benchmarked against a labeled set
  of question/answer pairs — CUAD's own QA annotations could be reused
  for this in a future pass.
- Dev/testing was done on a 25-contract subset; full-scale (510
  contracts) behavior for latency and retrieval quality is not yet
  measured.

## Running locally

```bash
# Backend
cd project2-legal-rag
export OPENAI_API_KEY='sk-...'
export GROQ_API_KEY='gsk_...'
python -m backend.ingestion.ingest --data-dir data/contracts_dev_subset
uvicorn backend.api.main:app --reload

# Frontend
cd project2-legal-rag/frontend
npm install
npm run dev
```
