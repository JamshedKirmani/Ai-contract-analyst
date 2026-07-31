"""
Retrieval quality evaluation — hit-rate@k.

Why hit-rate@k (not answer-correctness) as the primary quality metric:
Answer-correctness needs an LLM-as-judge or human review, which is
expensive and somewhat subjective. Hit-rate@k is cheap, deterministic,
and isolates the retrieval layer specifically: "did the chunk containing
the actual answer show up in the top k retrieved results?" If retrieval
fails, no amount of prompt engineering on the generation side can produce
a correct answer — so this is the more fundamental metric to track first.

The eval set below is a small, hand-labeled set of (query, expected
source file) pairs built from the CUAD dev subset. Expand this list as
more query/answer pairs are identified during manual testing — 5-10
examples is a starting point, not a finished benchmark.
"""

from typing import List, Tuple
from llama_index.core.retrievers import QueryFusionRetriever

# (query, substring expected to appear in the correct source_name)
# Fill in / expand based on the actual contracts in your dev subset —
# open a couple of files in data/contracts_dev_subset/ and write
# questions you know the answer to.
EVAL_SET: List[Tuple[str, str]] = [
    ("What are the terms of the sponsorship agreement duration?", "DOMINIADVISORTRUST"),
    ("What does the strategic alliance agreement say about breach?", "CHERRYHILLMORTGAGE"),
    ("What is the term length in the supply agreement?", "ReynoldsConsumerProducts"),
]


def evaluate_hit_rate(
    retriever: QueryFusionRetriever,
    eval_set: List[Tuple[str, str]] = None,
    k: int = 5,
) -> dict:
    """
    For each (query, expected_source_substring) pair, retrieve top-k nodes
    and check whether any retrieved node's source_name contains the
    expected substring. Returns overall hit rate plus per-query detail
    for debugging which queries are failing.
    """
    eval_set = eval_set or EVAL_SET
    results = []

    for query, expected_substring in eval_set:
        retrieved = retriever.retrieve(query)[:k]
        hit = any(
            expected_substring.lower() in node.metadata.get("source_name", "").lower()
            for node in retrieved
        )
        results.append({
            "query": query,
            "expected_substring": expected_substring,
            "hit": hit,
            "retrieved_sources": [n.metadata.get("source_name") for n in retrieved],
        })

    hit_count = sum(1 for r in results if r["hit"])
    return {
        "hit_rate": round(hit_count / len(results), 3) if results else 0,
        "num_queries": len(results),
        "num_hits": hit_count,
        "details": results,
    }
