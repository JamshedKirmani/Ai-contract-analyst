"""
Retrieval evaluation script — measures Hit Rate@k and MRR for the hybrid
retriever, using CUAD's own question/answer pairs as ground truth.

Why this works without building a separate eval dataset:
Every CUAD contract comes with ~41 pre-written questions about specific
clause types (e.g. "Highlight the parts... related to 'Termination For
Convenience'"). We already know which contract each question belongs to
(it's whichever document that question's contract was extracted from).
So for each question, "did retrieval find the right contract?" is a
question we can answer automatically — no manual labeling needed.

What this measures: RETRIEVAL accuracy only (did the right document show
up in the top-k results), not generation accuracy (whether the LLM's
final answer was correct). See the case study notes for why these are
evaluated separately.

Usage:
    python scripts/evaluate_retrieval.py
"""

import json
import os
import random
import re

from dotenv import load_dotenv
load_dotenv()

from backend.chat.query_engine import RagSystem

DATA_DIR = "data"
CUAD_JSON_PATH = os.path.join(DATA_DIR, "cuad_extracted", "CUADv1.json")
SUBSET_SIZE = 25
TOP_K = 5


def safe_filename(title: str, idx: int) -> str:
    """Must exactly match scripts/download_data.py's naming scheme, so
    filenames reconstructed here line up with what's actually on disk
    and in the ingested index."""
    name = re.sub(r"[^A-Za-z0-9_\-]", "_", title)[:80]
    return f"{idx:03d}_{name}.txt"


def load_eval_questions():
    """
    Reconstructs the same 25-contract subset used by download_data.py
    (same random seed, same sampling call) and pulls out every answerable
    question for each contract, paired with the filename it should be
    retrieved from.
    """
    with open(CUAD_JSON_PATH, encoding="utf-8") as f:
        data = json.load(f)

    random.seed(42)
    entries = random.sample(data["data"], SUBSET_SIZE)

    eval_cases = []
    for idx, entry in enumerate(entries):
        expected_filename = safe_filename(entry["title"], idx)
        for paragraph in entry["paragraphs"]:
            for qa in paragraph["qas"]:
                if qa.get("is_impossible", True):
                    continue  # this clause type doesn't apply to this contract
                if not qa.get("answers"):
                    continue
                eval_cases.append(
                    {
                        "question": qa["question"],
                        "expected_filename": expected_filename,
                    }
                )
    return eval_cases


def evaluate(rag: RagSystem, eval_cases, top_k=TOP_K):
    hits = 0
    reciprocal_ranks = []

    for i, case in enumerate(eval_cases, 1):
        results = rag.retriever.retrieve(case["question"])
        retrieved_filenames = [
            r.node.metadata.get("source_name", "") for r in results[:top_k]
        ]

        if case["expected_filename"] in retrieved_filenames:
            hits += 1
            rank = retrieved_filenames.index(case["expected_filename"]) + 1
            reciprocal_ranks.append(1 / rank)
        else:
            reciprocal_ranks.append(0)

        if i % 20 == 0:
            print(f"  ...{i}/{len(eval_cases)} questions evaluated")

    hit_rate = hits / len(eval_cases) * 100
    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)
    return hit_rate, mrr


def main():
    print("Reconstructing eval question set from CUAD...")
    eval_cases = load_eval_questions()
    print(f"  -> {len(eval_cases)} answerable questions across {SUBSET_SIZE} contracts")

    print("Loading RAG system (persisted index + retriever)...")
    rag = RagSystem()

    print(f"Running retrieval for all {len(eval_cases)} questions (top_k={TOP_K})...")
    hit_rate, mrr = evaluate(rag, eval_cases, top_k=TOP_K)

    print("\n--- Results ---")
    print(f"Hit Rate@{TOP_K}: {hit_rate:.1f}%")
    print(f"MRR: {mrr:.3f}")

    # Save results for the case study
    os.makedirs("metrics", exist_ok=True)
    with open("metrics/retrieval_eval.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "num_questions": len(eval_cases),
                "top_k": TOP_K,
                "hit_rate_percent": round(hit_rate, 1),
                "mrr": round(mrr, 3),
            },
            f,
            indent=2,
        )
    print("\nSaved to metrics/retrieval_eval.json")


if __name__ == "__main__":
    main()