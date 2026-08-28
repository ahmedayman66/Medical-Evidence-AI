"""
Tests for CrossEncoder and MetadataAwareReranker with clinical recommendation prior.
"""

from __future__ import annotations

import pytest
from ai.retrieval.reranker import (
    CrossEncoderReranker,
    MetadataAwareReranker,
    DEFAULT_RECOMMENDATION_BOOST,
)


def test_metadata_aware_prior_boost() -> None:
    reranker = MetadataAwareReranker(model_name=None, recommendation_boost=0.08)

    rec_cand = {"chunk_id": "c1", "text": "Clinical recommendation", "content_type": "recommendation"}
    supp_cand = {"chunk_id": "c2", "text": "Supporting context", "content_type": "supporting"}

    score_rec, boost_rec = reranker._compute_candidate_score(rec_cand, 0.70)
    score_supp, boost_supp = reranker._compute_candidate_score(supp_cand, 0.70)

    assert boost_rec == 0.08
    assert score_rec == pytest.approx(0.78)

    assert boost_supp == 0.00
    assert score_supp == pytest.approx(0.70)


def test_standard_reranker_no_boost() -> None:
    reranker = CrossEncoderReranker(model_name=None, metadata_aware=False)
    rec_cand = {"chunk_id": "c1", "text": "Clinical recommendation", "content_type": "recommendation"}

    score_rec, boost_rec = reranker._compute_candidate_score(rec_cand, 0.70)
    assert boost_rec == 0.00
    assert score_rec == pytest.approx(0.70)
