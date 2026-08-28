"""
Tests for chunk metadata integrity and clinical evidence requirements.
"""

from __future__ import annotations

import re
import pytest
from ai.configs.settings import get_settings
from ai.utils import load_jsonl


def test_chunk_metadata_schema_integrity() -> None:
    settings = get_settings()
    chunks = load_jsonl(settings.paths.chunks_file)

    required_keys = {
        "chunk_id",
        "document_id",
        "document_name",
        "organization",
        "section_title",
        "text",
        "content_type",
    }

    for chunk in chunks:
        cid = chunk["chunk_id"]
        # Required top-level keys present
        assert required_keys.issubset(chunk.keys()), f"Chunk {cid} missing fields: {required_keys - set(chunk.keys())}"

        # Valid organizations
        org = chunk["organization"]
        assert "NICE" in org or "WHO" in org or "World Health" in org, f"Unexpected org: {org}"

        meta = chunk.get("metadata", {})
        source_url = chunk.get("source_url") or meta.get("source_url", "")
        assert source_url.startswith("https://"), f"Chunk {cid} invalid source_url: {source_url}"

        # Content type
        assert chunk["content_type"] in {"recommendation", "supporting", "narrative", "section", "table"}
