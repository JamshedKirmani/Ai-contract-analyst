"""
Metrics collection — latency tracking for retrieval and generation steps.

Why measure retrieval and generation separately (not just total time):
If latency is bad, "where" matters for fixing it. Slow retrieval usually
means the vector DB or BM25 index needs tuning (or fewer candidates).
Slow generation usually means the LLM call itself, or an overly long
prompt/context window. Logging both separately turns "the bot feels slow"
into an actionable diagnosis.

Metrics are appended to a CSV so they accumulate across runs and can be
opened directly in a spreadsheet, or read back for the case study.
"""

import csv
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone

DEFAULT_METRICS_PATH = "./metrics/query_log.csv"

CSV_HEADERS = [
    "timestamp",
    "query",
    "retrieval_latency_ms",
    "generation_latency_ms",
    "total_latency_ms",
    "num_sources_returned",
]


@contextmanager
def timer():
    """Context manager that yields a dict; dict['ms'] is set on exit."""
    result = {}
    start = time.perf_counter()
    try:
        yield result
    finally:
        result["ms"] = round((time.perf_counter() - start) * 1000, 1)


def log_query_metrics(
    query: str,
    retrieval_ms: float,
    generation_ms: float,
    num_sources: int,
    path: str = DEFAULT_METRICS_PATH,
) -> None:
    """
    Append one query's timing to the metrics CSV. Creates the file with
    headers on first write.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    file_exists = os.path.isfile(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(CSV_HEADERS)
        writer.writerow([
            datetime.now(timezone.utc).isoformat(),
            query,
            retrieval_ms,
            generation_ms,
            round(retrieval_ms + generation_ms, 1),
            num_sources,
        ])


def summarize_metrics(path: str = DEFAULT_METRICS_PATH) -> dict:
    """
    Read the metrics CSV and return summary stats (mean/p50/p95 latency)
    for the case study writeup.
    """
    if not os.path.isfile(path):
        return {"error": f"No metrics logged yet at {path}"}

    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        return {"error": "Metrics file is empty"}

    totals = sorted(float(r["total_latency_ms"]) for r in rows)
    n = len(totals)

    def percentile(p):
        idx = min(int(n * p), n - 1)
        return totals[idx]

    return {
        "num_queries": n,
        "mean_total_latency_ms": round(sum(totals) / n, 1),
        "p50_total_latency_ms": percentile(0.50),
        "p95_total_latency_ms": percentile(0.95),
        "min_latency_ms": totals[0],
        "max_latency_ms": totals[-1],
    }
