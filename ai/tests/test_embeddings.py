"""
Tests for embeddings: EmbeddingModel, matrix shape, normalization, and chunk alignment.
"""

from __future__ import annotations

import numpy as np
import pytest

from ai.configs.settings import get_settings
from ai.utils import load_json, load_jsonl, load_npz_embeddings


def test_final_embeddings_alignment_and_normalization() -> None:
    settings = get_settings()
    emb_path = settings.paths.embeddings_file
    meta_path = settings.paths.embedding_metadata_file
    chk_path = settings.paths.chunks_file

    assert emb_path.exists(), f"Embeddings NPZ missing: {emb_path}"
    assert meta_path.exists(), f"Embedding metadata missing: {meta_path}"
    assert chk_path.exists(), f"Chunks JSONL missing: {chk_path}"

    embeddings, emb_chunk_ids = load_npz_embeddings(emb_path)
    metadata = load_json(meta_path)
    chunks = load_jsonl(chk_path)
    chunk_ids = [c["chunk_id"] for c in chunks]

    # Shape: (107, 1024)
    assert embeddings.shape == (len(chunks), 1024)
    assert metadata["model_name"] == "BAAI/bge-m3"
    assert metadata["embedding_dimension"] == 1024
    assert metadata["num_chunks"] == len(chunks)

    # Finite values
    assert np.isfinite(embeddings).all()

    # Exact chunk ID ordering
    assert emb_chunk_ids == chunk_ids

    # Unit normalization
    norms = np.linalg.norm(embeddings, axis=1)
    max_norm_err = np.max(np.abs(norms - 1.0))
    assert max_norm_err < 1e-4, f"Embeddings not unit normalized: max error {max_norm_err}"
