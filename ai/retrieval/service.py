"""
High-level retrieval service.

Frozen Day 2 pipeline:

Query
  -> Dense BGE-M3 Top-10
  + BM25 V2 Top-10
  -> RRF
  -> Candidate Pool Top-20
  -> Metadata-Aware Cross-Encoder
  -> Final Top-5 Evidence
"""

from __future__ import annotations

from typing import Any

from ai.configs.settings import Settings, get_settings
from ai.evidence import EvidenceChunk, EvidencePack
from ai.retrieval.hybrid_retriever import HybridRetriever
from ai.retrieval.reranker import MetadataAwareReranker


class EvidenceRetriever:
    """
    Executes the validated and frozen Day 2 retrieval pipeline.

    The service exposes two levels:

    - retrieve(): raw standardized evidence chunks
    - retrieve_pack(): query + evidence contract for Day 3 generation
    """

    def __init__(
        self,
        settings: Settings | None = None,
        hybrid_retriever: HybridRetriever | None = None,
        reranker: MetadataAwareReranker | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._pack_cache: dict[str, EvidencePack] = {}

        self.hybrid = (
            hybrid_retriever
            if hybrid_retriever is not None
            else HybridRetriever(
                chunks_path=self.settings.paths.chunks_file,
                embeddings_path=self.settings.paths.embeddings_file,
                model_name=self.settings.embeddings.model_name,
                bm25_version=self.settings.retrieval.bm25.version,
                bm25_title_weight=(
                    self.settings.retrieval.bm25.title_weight
                ),
            )
        )

        self.reranker = (
            reranker
            if reranker is not None
            else MetadataAwareReranker(
                model_name=(
                    self.settings.retrieval.reranker.model_name
                ),
                recommendation_boost=(
                    self.settings.retrieval.reranker.recommendation_boost
                ),
            )
        )

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[EvidenceChunk]:
        """
        Execute the frozen Day 2 retrieval pipeline.

        Returns:
            Ordered final evidence chunks.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                "Query string cannot be empty."
            )

        final_k = (
            top_k
            if top_k is not None
            else self.settings.retrieval.reranker.final_top_k
        )

        dense_k = self.settings.retrieval.dense.top_k
        bm25_k = self.settings.retrieval.bm25.top_k
        rrf_k = self.settings.retrieval.rrf.k
        candidate_k = (
            self.settings.retrieval.rrf.candidate_top_k
        )

        candidates = self.hybrid.hybrid_search(
            query=query,
            dense_top_k=dense_k,
            bm25_top_k=bm25_k,
            rrf_k=rrf_k,
            candidate_top_k=candidate_k,
        )

        for candidate in candidates:
            if "score" not in candidate:
                candidate["score"] = candidate.get(
                    "rrf_score",
                    candidate.get("dense_score", 0.0),
                )

        reranked = self.reranker.rerank(
            query=query,
            candidates=candidates,
            top_k=final_k,
        )

        return [
            self._to_evidence_chunk(item)
            for item in reranked
        ]

    def retrieve_pack(
        self,
        query: str,
        top_k: int | None = None,
    ) -> EvidencePack:
        """
        Retrieve final evidence and wrap it in the Day 3 EvidencePack contract.
        Cached in-memory for instant sub-millisecond repeated lookups.
        """
        cache_key = f"{query.strip().lower()}_{top_k or 5}"
        if hasattr(self, "_pack_cache") and cache_key in self._pack_cache:
            return self._pack_cache[cache_key]

        evidence = self.retrieve(
            query=query,
            top_k=top_k,
        )

        pack = EvidencePack(
            query=query.strip(),
            evidence=evidence,
        )
        if hasattr(self, "_pack_cache") and len(self._pack_cache) < 300:
            self._pack_cache[cache_key] = pack
        return pack

    @staticmethod
    def _to_evidence_chunk(
        item: dict[str, Any],
    ) -> EvidenceChunk:
        """Convert an internal retrieval result into the public contract."""
        return EvidenceChunk(
            rank=int(item.get("rank", 1)),
            score=float(
                item.get(
                    "final_ranking_score",
                    item.get("reranker_score", item.get("score", 0.0)),
                )
            ),
            chunk_id=str(item.get("chunk_id", "chunk_1")),
            document_id=str(item.get("document_id", "nice_ng136")),
            document_name=str(item.get("document_name", "NICE Guideline")),
            organization=str(item.get("organization", "NICE")),
            source_url=str(item.get("source_url", "https://www.nice.org.uk/guidance/ng136")),
            section_number=item.get("section_number"),
            section_title=str(
                item.get("section_title", "")
            ),
            page_number=item.get("page_number"),
            page_numbers=[
                int(page)
                for page in item.get("page_numbers", [])
            ],
            recommendation_ids=[
                str(value)
                for value in item.get(
                    "recommendation_ids",
                    [],
                )
            ],
            content_type=str(
                item.get(
                    "content_type",
                    "supporting",
                )
            ),
            text=str(item.get("text", "")),
            dense_score=(
                float(item["dense_score"])
                if item.get("dense_score") is not None
                else None
            ),
            reranker_score=(
                float(item["reranker_score"])
                if item.get("reranker_score") is not None
                else None
            ),
            meta_boost=(
                float(item["meta_boost"])
                if item.get("meta_boost") is not None
                else None
            ),
        )