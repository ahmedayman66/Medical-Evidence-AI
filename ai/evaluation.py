"""
Clinical evidence evaluation module for medical-evidence-rag.

Contains:
- Evidence-level & section-level relevance definitions
- Standard IR metrics (Precision@K, Reciprocal Rank, Recall@K)
- Comprehensive evaluation engine across multi-strategy benchmarks
"""

from __future__ import annotations

from typing import Any


# ============================================================
# RELEVANCE DEFINITION & GROUND TRUTH
# ============================================================

def is_relevant(chunk: dict[str, Any], item: dict[str, Any]) -> bool:
    """
    Primary recommendation evidence relevance contract:
    - Out-of-scope queries cannot be relevant to any chunk.
    - Document ID must match expected_document.
    - If item specifies expected_recommendations, chunk must be content_type="recommendation"
      and share at least one recommendation ID with the expected list.
    - If no expected_recommendations, chunk must match expected_section.
    """
    if item.get("out_of_scope", False):
        return False

    if chunk.get("document_id") != item.get("expected_document"):
        return False

    expected_recs = set(item.get("expected_recommendations", []))
    actual_recs = set(chunk.get("recommendation_ids", []))

    if chunk.get("content_type") == "recommendation" and (expected_recs & actual_recs):
        return True

    if not expected_recs and chunk.get("section_number") == item.get("expected_section"):
        return True

    return False


def is_section_evidence(chunk: dict[str, Any], item: dict[str, Any]) -> bool:
    """
    Section-level evidence match:
    Matches if document and section number match expected target.
    """
    return (
        not item.get("out_of_scope", False)
        and chunk.get("document_id") == item.get("expected_document")
        and chunk.get("section_number") == item.get("expected_section")
    )


def build_gt_map(
    chunks: list[dict[str, Any]],
    evaluation: list[dict[str, Any]],
) -> dict[str, set[str]]:
    """Build mapping from query ID to set of relevant ground truth chunk IDs."""
    gt: dict[str, set[str]] = {}
    for item in evaluation:
        if item.get("out_of_scope", False):
            continue
        gt[item["id"]] = {
            c["chunk_id"] for c in chunks if is_relevant(c, item)
        }
    return gt


# ============================================================
# METRICS
# ============================================================

def precision_at_k(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    k: int = 5,
) -> float:
    """Compute Precision@K."""
    top_k = results[:k]
    if not top_k:
        return 0.0
    return sum(is_relevant(r, item) for r in top_k) / len(top_k)


def reciprocal_rank(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    max_k: int = 5,
) -> float:
    """Compute Reciprocal Rank (1/rank of first relevant item)."""
    for rank, r in enumerate(results[:max_k], start=1):
        if is_relevant(r, item):
            return 1.0 / rank
    return 0.0


def recall_at_k(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    gt_ids: set[str],
    k: int = 5,
) -> float:
    """Compute Recall@K against ground truth chunk IDs."""
    if not gt_ids:
        return 0.0
    ret_ids = {r["chunk_id"] for r in results[:k]}
    return len(gt_ids & ret_ids) / len(gt_ids)


def compute_mean(values: list[float]) -> float:
    """Compute arithmetic mean of a float list."""
    return sum(values) / len(values) if values else 0.0


# ============================================================
# EVALUATION ENGINE
# ============================================================

def evaluate_strategy_results(
    strategy_name: str,
    results_per_query: list[tuple[dict[str, Any], list[dict[str, Any]]]],
    gt_map: dict[str, set[str]],
    latencies: list[float] | None = None,
    p3_weight: float = 0.60,
    p5_weight: float = 0.40,
    en_weight: float = 0.50,
    ar_weight: float = 0.50,
) -> dict[str, Any]:
    """
    Compute structured evaluation metrics for a single retrieval strategy.
    """
    metrics: dict[str, dict[str, list[float]]] = {
        "en": {"p3": [], "p5": [], "mrr": [], "recall5": []},
        "ar": {"p3": [], "p5": [], "mrr": [], "recall5": []},
    }
    per_query: list[dict[str, Any]] = []

    for item, results in results_per_query:
        is_oos = item.get("out_of_scope", False)
        lang = item["language"]
        qid = item["id"]

        if not is_oos:
            p3 = precision_at_k(results, item, 3)
            p5 = precision_at_k(results, item, 5)
            rr = reciprocal_rank(results, item, 5)
            gt_ids = gt_map.get(qid, set())
            rec5 = recall_at_k(results, item, gt_ids, 5)

            metrics[lang]["p3"].append(p3)
            metrics[lang]["p5"].append(p5)
            metrics[lang]["mrr"].append(rr)
            metrics[lang]["recall5"].append(rec5)

            first_rank = None
            for rk, r in enumerate(results[:5], 1):
                if is_relevant(r, item):
                    first_rank = rk
                    break

            per_query.append({
                "id": qid,
                "language": lang,
                "p_at_3": round(p3, 4),
                "p_at_5": round(p5, 4),
                "mrr": round(rr, 4),
                "recall_at_5": round(rec5, 4),
                "first_relevant_rank": first_rank,
                "top_5": [
                    {
                        "rank": i + 1,
                        "chunk_id": r["chunk_id"],
                        "content_type": r.get("content_type"),
                        "section_number": r.get("section_number"),
                        "relevant": is_relevant(r, item),
                    }
                    for i, r in enumerate(results[:5])
                ],
            })
        else:
            per_query.append({
                "id": qid,
                "language": lang,
                "out_of_scope": True,
            })

    en_p3 = compute_mean(metrics["en"]["p3"])
    en_p5 = compute_mean(metrics["en"]["p5"])
    en_mrr = compute_mean(metrics["en"]["mrr"])
    en_rec5 = compute_mean(metrics["en"]["recall5"])
    en_score = p3_weight * en_p3 + p5_weight * en_p5

    ar_p3 = compute_mean(metrics["ar"]["p3"])
    ar_p5 = compute_mean(metrics["ar"]["p5"])
    ar_mrr = compute_mean(metrics["ar"]["mrr"])
    ar_rec5 = compute_mean(metrics["ar"]["recall5"])
    ar_score = p3_weight * ar_p3 + p5_weight * ar_p5

    final_score = en_weight * en_score + ar_weight * ar_score
    avg_lat = compute_mean(latencies) if latencies else None

    return {
        "strategy": strategy_name,
        "english": {
            "p_at_3": round(en_p3, 4),
            "p_at_5": round(en_p5, 4),
            "mrr": round(en_mrr, 4),
            "recall_at_5": round(en_rec5, 4),
            "score": round(en_score, 4),
        },
        "arabic": {
            "p_at_3": round(ar_p3, 4),
            "p_at_5": round(ar_p5, 4),
            "mrr": round(ar_mrr, 4),
            "recall_at_5": round(ar_rec5, 4),
            "score": round(ar_score, 4),
        },
        "final_score": round(final_score, 4),
        "avg_latency_ms": round(avg_lat, 2) if avg_lat else None,
        "queries": per_query,
    }
