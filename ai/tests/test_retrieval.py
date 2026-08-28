"""
Tests for retrieval components: DenseRetriever, HybridRetriever, and Top-K retrieval contracts.
"""

from __future__ import annotations

import pytest


def test_dense_retriever_contract(shared_dense_retriever) -> None:
    retriever = shared_dense_retriever
    assert len(retriever.chunks) == 107
    assert retriever.embeddings.shape == (107, 1024)

    results = retriever.search("blood pressure targets", top_k=5)
    assert len(results) == 5

    for rank, r in enumerate(results, start=1):
        assert r["rank"] == rank
        assert "chunk_id" in r
        assert "score" in r
        assert -1.0 <= r["score"] <= 1.0


def test_hybrid_retriever_contract(shared_hybrid_retriever) -> None:
    retriever = shared_hybrid_retriever
    results = retriever.hybrid_search(
        "combination therapy for hypertension",
        dense_top_k=10,
        bm25_top_k=10,
        rrf_k=60,
        candidate_top_k=5,
    )
    assert len(results) == 5

    for rank, r in enumerate(results, start=1):
        assert r["rank"] == rank
        assert "retrieval_sources" in r
        assert len(r["retrieval_sources"]) >= 1


def test_chroma_vector_store_direct(session_settings, shared_embedding_model) -> None:
    from ai.retrieval.chroma_store import ChromaVectorStore
    store = ChromaVectorStore(persist_directory=session_settings.paths.chroma_db_dir)
    count = store.collection_count("medical_guidelines")
    assert count >= 35

    query = "first-line treatment for hypertension"
    query_vec = shared_embedding_model.encode(query, normalize_embeddings=True)
    results = store.search_by_vector(query_vector=query_vec, top_k=3, collection_name="medical_guidelines")
    assert len(results) == 3
    for r in results:
        assert "chunk_id" in r
        assert "score" in r
        assert "text" in r
        assert -1.0 <= r["score"] <= 1.0

