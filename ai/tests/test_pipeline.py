"""
Tests for EvidenceRetriever service and end-to-end pipeline execution.
"""

from __future__ import annotations

import pytest
from ai.retrieval.service import EvidenceChunk


def test_evidence_retriever_empty_query_raises(shared_evidence_retriever) -> None:
    with pytest.raises(ValueError):
        shared_evidence_retriever.retrieve("")


def test_evidence_retriever_contract_and_traceability(shared_evidence_retriever) -> None:
    query = "How should hypertension be confirmed after a clinic blood pressure of 140/90 mmHg or higher?"
    results = shared_evidence_retriever.retrieve(query=query, top_k=5)

    assert len(results) == 5

    for rank, ev in enumerate(results, start=1):
        assert isinstance(ev, EvidenceChunk)
        assert ev.rank == rank
        assert isinstance(ev.score, float)
        assert ev.chunk_id
        assert ev.document_name
        assert "NICE" in ev.organization or "WHO" in ev.organization
        assert ev.source_url.startswith("https://")
        assert isinstance(ev.page_numbers, list)
        assert ev.text.strip()

    # Verify dictionary serialization
    dict_repr = results[0].to_dict()
    assert "chunk_id" in dict_repr
    assert "score" in dict_repr
    assert "page_numbers" in dict_repr
