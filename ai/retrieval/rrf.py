from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable


def reciprocal_rank_fusion(
    ranked_lists: Iterable[list[dict[str, Any]]],
    rrf_k: int = 60,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Fuse ranked result lists by chunk_id using reciprocal rank fusion."""
    if rrf_k <= 0:
        raise ValueError("rrf_k must be > 0")
    if top_k <= 0:
        raise ValueError("top_k must be > 0")

    fused_scores: defaultdict[str, float] = defaultdict(float)
    payloads: dict[str, dict[str, Any]] = {}
    contributions: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)

    for source_name, ranked in enumerate(ranked_lists):
        for rank, item in enumerate(ranked, start=1):
            chunk_id = item["chunk_id"]
            fused_scores[chunk_id] += 1.0 / (rrf_k + rank)
            payloads.setdefault(chunk_id, dict(item))
            contributions[chunk_id].append(
                {
                    "source": source_name,
                    "rank": rank,
                }
            )

    ordered_ids = sorted(
        fused_scores,
        key=lambda cid: (-fused_scores[cid], cid),
    )[:top_k]

    results: list[dict[str, Any]] = []
    for final_rank, chunk_id in enumerate(ordered_ids, start=1):
        item = dict(payloads[chunk_id])
        item["rrf_score"] = float(fused_scores[chunk_id])
        item["rrf_contributions"] = contributions[chunk_id]
        item["rank"] = final_rank
        results.append(item)

    return results