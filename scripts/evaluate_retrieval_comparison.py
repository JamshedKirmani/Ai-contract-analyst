"""
Comparison evaluation — runs the same 362 CUAD questions through THREE
retrievers separately: vector-only, BM25-only, and the hybrid (BM25 +
vector, fused via RRF). Prints Hit Rate@5 and MRR for each, side by side.

This is the evidence for whether hybrid retrieval was actually worth
building, vs just using plain vector search (Project 1's approach).

Usage:
    python -m scripts.evaluate_retrieval_comparison
"""

import json
import os

from dotenv import load_dotenv
load_dotenv()

from llama_index.retrievers.bm25 import BM25Retriever

from backend.chat.query_engine import RagSystem
from scripts.evaluate_retrieval import load_eval_questions, TOP_K


def evaluate_retriever(retriever, eval_cases, top_k=TOP_K):
    hits = 0
    reciprocal_ranks = []

    for case in eval_cases:
        results = retriever.retrieve(case["question"])
        retrieved_filenames = [
            r.node.metadata.get("source_name", "") for r in results[:top_k]
        ]

        if case["expected_filename"] in retrieved_filenames:
            hits += 1
            rank = retrieved_filenames.index(case["expected_filename"]) + 1
            reciprocal_ranks.append(1 / rank)
        else:
            reciprocal_ranks.append(0)

    hit_rate = hits / len(eval_cases) * 100
    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)
    return hit_rate, mrr


def main():
    print("Reconstructing eval question set from CUAD...")
    eval_cases = load_eval_questions()
    print(f"  -> {len(eval_cases)} answerable questions\n")

    print("Loading RAG system (persisted index + retriever)...")
    rag = RagSystem()

    vector_retriever = rag.vector_index.as_retriever(similarity_top_k=TOP_K)
    bm25_retriever = BM25Retriever.from_defaults(
        nodes=rag.nodes, similarity_top_k=TOP_K
    )
    hybrid_retriever = rag.retriever  # already built with RRF fusion

    results = {}
    for name, retriever in [
        ("vector_only", vector_retriever),
        ("bm25_only", bm25_retriever),
        ("hybrid_rrf", hybrid_retriever),
    ]:
        print(f"Evaluating {name}...")
        hit_rate, mrr = evaluate_retriever(retriever, eval_cases)
        results[name] = {"hit_rate_percent": round(hit_rate, 1), "mrr": round(mrr, 3)}
        print(f"  Hit Rate@{TOP_K}: {hit_rate:.1f}%   MRR: {mrr:.3f}\n")

    print("--- Summary ---")
    print(f"{'Retriever':<15} {'Hit Rate@5':<12} {'MRR':<8}")
    for name, r in results.items():
        print(f"{name:<15} {r['hit_rate_percent']:<12} {r['mrr']:<8}")

    os.makedirs("metrics", exist_ok=True)
    with open("metrics/retrieval_comparison.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nSaved to metrics/retrieval_comparison.json")


if __name__ == "__main__":
    main()
