"""
Tests for Reciprocal Rank Fusion (RRF).
"""

from __future__ import annotations

import pytest
from ai.retrieval.rrf import reciprocal_rank_fusion


def test_rrf_scoring_and_determinism() -> None:
    list_1 = [
        {"chunk_id": "doc_A", "text": "A"},
        {"chunk_id": "doc_B", "text": "B"},
        {"chunk_id": "doc_C", "text": "C"},
    ]
    list_2 = [
        {"chunk_id": "doc_B", "text": "B"},
        {"chunk_id": "doc_A", "text": "A"},
        {"chunk_id": "doc_D", "text": "D"},
    ]

    fused = reciprocal_rank_fusion([list_1, list_2], rrf_k=60, top_k=4)
    assert len(fused) == 4

    # Both doc_A and doc_B have identical scores: 1/(60+1) + 1/(60+2)
    expected_top_score = 1.0 / 61.0 + 1.0 / 62.0
    assert fused[0]["rrf_score"] == pytest.approx(expected_top_score)
    assert fused[1]["rrf_score"] == pytest.approx(expected_top_score)

    fused_ids = {fused[0]["chunk_id"], fused[1]["chunk_id"]}
    assert fused_ids == {"doc_A", "doc_B"}


def test_rrf_empty_input() -> None:
    fused = reciprocal_rank_fusion([], rrf_k=60, top_k=5)
    assert fused == []
