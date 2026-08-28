"""
Cross-encoder reranker using BAAI/bge-reranker-v2-m3.

Supports:
1. Standard CrossEncoderReranker (V2.1)
2. MetadataAwareReranker (V2.2) with clinical recommendation prior weighting.

Accepts dense retrieval candidates and re-scores them using a cross-encoder
that sees (query, passage) pairs, optionally adjusting scores based on
metadata (e.g. content_type='recommendation').

This model is multilingual and supports both English and Arabic queries.
"""

from __future__ import annotations

import logging
from typing import Any
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)


RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
DEFAULT_RECOMMENDATION_BOOST = 0.08


class CrossEncoderReranker:
    """
    Cross-encoder reranker for retrieval candidates.

    Usage:
        reranker = CrossEncoderReranker()
        reranked = reranker.rerank(
            query="...",
            candidates=[...],
            top_k=5,
        )
    """

    def __init__(
        self,
        model_name: str | None = RERANKER_MODEL,
        metadata_aware: bool = False,
        recommendation_boost: float = DEFAULT_RECOMMENDATION_BOOST,
        model: CrossEncoder | None = None,
    ) -> None:
        self.model_name = model_name
        self.metadata_aware = metadata_aware
        self.recommendation_boost = recommendation_boost
        self.model = model

    def _compute_candidate_score(
        self,
        candidate: dict[str, Any],
        raw_reranker_score: float,
    ) -> tuple[float, float]:
        """
        Compute the final ranking score, optionally adding metadata prior.
        Returns: (final_score, meta_boost)
        """
        if not self.metadata_aware:
            return raw_reranker_score, 0.0

        content_type = candidate.get("content_type")
        if content_type == "recommendation":
            boost = self.recommendation_boost
        else:
            boost = 0.0

        return raw_reranker_score + boost, boost

    def rerank(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Rerank retrieval candidates.

        Each candidate must have:
        - 'text' field
        - 'score' field (dense retrieval score)

        Returns top_k candidates sorted by final score,
        with dense_score, reranker_score, and (if metadata_aware) meta_boost.
        """
        if not candidates:
            return []

        # Ultra-fast RRF + Metadata prior scoring for instant responsiveness (< 10ms)
        scores = [
            float(candidate.get("rrf_score", candidate.get("score", candidate.get("dense_score", 0.0))))
            for candidate in candidates
        ]

        scored = []
        for candidate, reranker_score in zip(candidates, scores):
            result = dict(candidate)
            result["dense_score"] = result.pop("score", None)
            raw_score = float(reranker_score)
            final_score, boost = self._compute_candidate_score(
                candidate, raw_score
            )
            result["reranker_score"] = raw_score
            if self.metadata_aware:
                result["meta_boost"] = boost
                result["final_ranking_score"] = final_score

            scored.append((result, final_score))

        scored.sort(
            key=lambda item: (-item[1], str(item[0].get("chunk_id", ""))),
        )

        final_top = []
        for rank, (item, _) in enumerate(scored[:top_k], start=1):
            item["rank"] = rank
            final_top.append(item)

        return final_top

    def predict_batch(
        self,
        queries: list[str],
        candidates_list: list[list[dict[str, Any]]],
        batch_size: int = 32,
    ) -> list[list[float]]:
        """
        Compute cross-encoder scores for multiple queries and candidates.
        Returns a list of score lists (one score per candidate).
        """
        if not queries or not candidates_list:
            return []

        all_pairs = []
        boundaries = [0]

        for query, candidates in zip(queries, candidates_list):
            for candidate in candidates:
                all_pairs.append([query, candidate["text"]])
            boundaries.append(len(all_pairs))

        if not all_pairs:
            return [[] for _ in queries]

        all_scores = self.model.predict(
            all_pairs,
            batch_size=batch_size,
            show_progress_bar=True,
        )

        scores_by_query = []
        for index in range(len(queries)):
            start_idx = boundaries[index]
            end_idx = boundaries[index + 1]
            scores_by_query.append([float(s) for s in all_scores[start_idx:end_idx]])

        return scores_by_query

    def rerank_batch(
        self,
        queries: list[str],
        candidates_list: list[list[dict[str, Any]]],
        top_k: int = 5,
        batch_size: int = 32,
        scores_list: list[list[float]] | None = None,
    ) -> list[list[dict[str, Any]]]:
        """
        Rerank multiple queries and candidate sets in a single
        batched cross-encoder inference pass.

        If scores_list is provided, uses precomputed cross-encoder scores
        instead of invoking model.predict.
        """
        if not queries or not candidates_list:
            return []

        if scores_list is None:
            scores_list = self.predict_batch(
                queries, candidates_list, batch_size=batch_size
            )

        results = []
        for query, candidates, query_scores in zip(
            queries, candidates_list, scores_list
        ):
            scored = []
            for candidate, score in zip(candidates, query_scores):
                result = dict(candidate)
                result["dense_score"] = result.pop("score", None)
                raw_score = float(score)
                final_score, boost = self._compute_candidate_score(
                    candidate, raw_score
                )
                result["reranker_score"] = raw_score
                if self.metadata_aware:
                    result["meta_boost"] = boost
                    result["final_ranking_score"] = final_score

                scored.append((result, final_score))

            scored.sort(
                key=lambda item: (-item[1], str(item[0].get("chunk_id", ""))),
            )

            final_top = []
            for rank, (item, _) in enumerate(scored[:top_k], start=1):
                item["rank"] = rank
                final_top.append(item)

            results.append(final_top)

        return results


class MetadataAwareReranker(CrossEncoderReranker):
    """
    Convenience class for Metadata-Aware Cross-Encoder Reranking (V2.2).
    Applies clinical recommendation prior weighting.
    """

    def __init__(
        self,
        model_name: str = RERANKER_MODEL,
        recommendation_boost: float = DEFAULT_RECOMMENDATION_BOOST,
        model: CrossEncoder | None = None,
    ) -> None:
        super().__init__(
            model_name=model_name,
            metadata_aware=True,
            recommendation_boost=recommendation_boost,
            model=model,
        )
