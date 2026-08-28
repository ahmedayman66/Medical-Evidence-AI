"""
Tests for chunking logic: ChunkingConfig, ContentUnit packing, and size constraints.
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from ai.ingestion.chunker import (
    ChunkingConfig,
    ContentUnit,
    build_content_units,
    pack_units_into_chunks,
    estimate_tokens,
)
from ai.configs.settings import get_settings


def test_chunking_config_invariants() -> None:
    # Valid config
    cfg = ChunkingConfig(min_tokens=400, target_tokens=700, max_tokens=800, overlap_tokens=75)
    assert cfg.min_tokens == 400
    assert cfg.target_tokens == 700
    assert cfg.max_tokens == 800
    assert cfg.overlap_tokens == 75

    # Invalid min_tokens <= 0
    with pytest.raises(ValueError):
        ChunkingConfig(min_tokens=0, target_tokens=700, max_tokens=800)

    # Invalid target < min
    with pytest.raises(ValueError):
        ChunkingConfig(min_tokens=500, target_tokens=400, max_tokens=800)

    # Invalid max < target
    with pytest.raises(ValueError):
        ChunkingConfig(min_tokens=400, target_tokens=700, max_tokens=600)

    # Invalid overlap >= max
    with pytest.raises(ValueError):
        ChunkingConfig(min_tokens=400, target_tokens=700, max_tokens=800, overlap_tokens=800)


def test_official_chunks_token_bounds() -> None:
    settings = get_settings()
    chunks_path = settings.paths.chunks_file
    assert chunks_path.exists(), f"Chunks file missing at {chunks_path}"

    with chunks_path.open("r", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f if line.strip()]

    assert len(chunks) == 107, f"Expected 107 official chunks, got {len(chunks)}"

    for chunk in chunks:
        tokens = chunk.get("token_count_estimate") or chunk.get("token_count", 0)
        # Upper target is <= 800 tokens (with section boundary tolerance up to 1200)
        assert tokens <= 1200, f"Chunk {chunk['chunk_id']} has {tokens} tokens > 1200"
        assert len(chunk["text"]) > 50, f"Chunk {chunk['chunk_id']} text is too short"
