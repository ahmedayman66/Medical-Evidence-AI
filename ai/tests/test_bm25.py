"""
Tests for BM25 lexical retriever: V1, V2, tokenization, normalization, and title weighting.
"""

from __future__ import annotations

import pytest
from ai.retrieval.bm25 import (
    BM25Retriever,
    BM25RetrieverV2,
    normalize_text,
    tokenize,
    tokenize_v2,
)
from ai.configs.settings import get_settings
from ai.utils import load_jsonl


@pytest.fixture
def sample_corpus() -> list[dict]:
    settings = get_settings()
    return load_jsonl(settings.paths.chunks_file)


def test_arabic_normalization_preserves_taa_marbuta() -> None:
    text = "أدوية لِخَفْضِ ضغط الدم في العيادة"
    norm = normalize_text(text)
    # Alef variants normalized
    assert "أ" not in norm
    assert "ا" in norm
    # Diacritics removed
    assert "ِ" not in norm
    # Taa Marbuta preserved
    assert "ة" in norm


def test_bm25_v2_english_stopwords() -> None:
    text = "What is the recommended target blood pressure for adults?"
    tokens = tokenize_v2(text, remove_stopwords=True)
    assert "what" not in tokens
    assert "is" not in tokens
    assert "the" not in tokens
    assert "for" not in tokens
    assert "recommended" in tokens
    assert "target" in tokens
    assert "pressure" in tokens


def test_bm25_v2_title_weighting(sample_corpus: list[dict]) -> None:
    bm25 = BM25RetrieverV2(sample_corpus, title_weight=0.5)
    results = bm25.search("Cardiovascular risk assessment", top_k=5)
    assert len(results) == 5
    top_chunk = results[0]
    assert "cardiovascular" in top_chunk["section_title"].lower()
    assert top_chunk["rank"] == 1
