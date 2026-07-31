"""
Hybrid retrieval module — combines BM25 (keyword/lexical search) with
vector (semantic) search using Reciprocal Rank Fusion (RRF).

Why hybrid, and why RRF specifically:
Pure vector search (Project 1) misses exact-term matches — e.g. a query
for "Section 8.3" or an exact defined term like "Confidential Information"
may not be the top semantic match, but BM25 will find it instantly since
it's a literal keyword match. Combining both covers each other's blind
spots.

RRF combines the two ranked lists using only each result's *rank position*
(1st, 2nd, 3rd...), not their raw scores — this sidesteps the problem that
cosine similarity (vector) and BM25 scores live on completely different,
non-comparable scales. LlamaIndex's QueryFusionRetriever implements this
directly via mode="reciprocal_rerank".
"""

from typing import List, Optional
from llama_index.core import VectorStoreIndex
from llama_index.core.schema import BaseNode
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.core.llms import LLM
from llama_index.retrievers.bm25 import BM25Retriever

DEFAULT_TOP_K = 5


def build_hybrid_retriever(
    vector_index: VectorStoreIndex,
    nodes: List[BaseNode],
    llm: Optional[LLM] = None,
    similarity_top_k: int = DEFAULT_TOP_K,
) -> QueryFusionRetriever:
    """
    Build a hybrid retriever that fuses vector search results with BM25
    keyword search results via Reciprocal Rank Fusion.

    vector_index: the ChromaDB-backed VectorStoreIndex (from vectorstore/store.py)
    nodes: the same chunked Nodes used to build the vector index — BM25
           needs direct access to node text/tokens, it doesn't read from
           the vector store.
    llm: the LLM to use internally. QueryFusionRetriever falls back to a
         default (OpenAI) LLM if none is given — passing our Groq LLM
         explicitly avoids that, since we don't have an OpenAI key.
    """
    vector_retriever = vector_index.as_retriever(similarity_top_k=similarity_top_k)

    bm25_retriever = BM25Retriever.from_defaults(
        nodes=nodes,
        similarity_top_k=similarity_top_k,
    )

    fusion_retriever = QueryFusionRetriever(
        retrievers=[vector_retriever, bm25_retriever],
        llm=llm,
        similarity_top_k=similarity_top_k,
        num_queries=1,  # 1 = don't generate query variations, just fuse the two searches as-is
        mode="reciprocal_rerank",
        use_async=True,  # enables real parallel BM25+vector retrieval via achat()
    )
    return fusion_retriever