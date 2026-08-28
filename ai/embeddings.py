"""
Embedding model wrapper and matrix generation for medical-evidence-rag.

Default model: BAAI/bge-m3 (1024-dimensional bilingual representation).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
from sentence_transformers import SentenceTransformer

from ai.configs.settings import Settings, get_settings
from ai.utils import load_jsonl, save_json, save_npz_embeddings, setup_logger

logger = setup_logger("embeddings")
DEFAULT_MODEL_NAME = "BAAI/bge-m3"


class EmbeddingModel:
    """
    Wrapper around sentence-transformers embedding models.
    Default model is the validated BAAI/bge-m3 (1024-dimension).
    """

    def __init__(
        self,
        model_name: str | None = None,
        model: SentenceTransformer | None = None,
    ) -> None:
        if model is not None:
            self.model = model
            self.model_name = model_name or getattr(model, "model_name", DEFAULT_MODEL_NAME)
        else:
            if model_name is None:
                settings = get_settings()
                model_name = settings.embeddings.model_name or DEFAULT_MODEL_NAME
            self.model_name = model_name
            try:
                self.model = SentenceTransformer(model_name, device="cpu")
            except Exception:
                self.model = SentenceTransformer(model_name)


    def encode_documents(
        self,
        texts: list[str],
        normalize_embeddings: bool = True,
        batch_size: int = 16,
        show_progress_bar: bool = True,
    ) -> np.ndarray:
        """Encode corpus chunks to normalized float32 vectors."""
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=normalize_embeddings,
            batch_size=batch_size,
            show_progress_bar=show_progress_bar,
        )
        return np.asarray(embeddings, dtype=np.float32)

    def encode_query(
        self,
        query: str,
        normalize_embeddings: bool = True,
    ) -> np.ndarray:
        """Encode one clinical search query to a normalized float32 vector."""
        embedding = self.model.encode(
            query,
            normalize_embeddings=normalize_embeddings,
        )
        return np.asarray(embedding, dtype=np.float32)

    def get_dimension(self) -> int:
        """Return embedding vector dimension (1024 for BGE-M3)."""
        if hasattr(self.model, "get_sentence_embedding_dimension"):
            return int(self.model.get_sentence_embedding_dimension())
        return 1024


def build_embeddings_from_chunks(
    chunks_path: Path,
    output_path: Path,
    metadata_path: Path,
    model_name: str = "BAAI/bge-m3",
    batch_size: int = 16,
) -> tuple[np.ndarray, list[str]]:
    """
    Encode chunks into normalized BGE-M3 vectors and save to compressed NPZ.
    """
    chunks = load_jsonl(chunks_path)
    if not chunks:
        raise ValueError(f"No chunks found in {chunks_path}")

    logger.info(f"Loaded {len(chunks)} chunks from {chunks_path}")
    logger.info(f"Loading embedding model: {model_name}")

    model = EmbeddingModel(model_name=model_name)
    dimension = model.get_dimension()
    texts = [c["text"] for c in chunks]
    chunk_ids = [c["chunk_id"] for c in chunks]

    logger.info(f"Encoding {len(texts)} chunks (dim={dimension})...")
    embeddings = model.encode_documents(
        texts,
        normalize_embeddings=True,
        batch_size=batch_size,
        show_progress_bar=True,
    )

    if embeddings.shape != (len(chunks), dimension):
        raise RuntimeError(f"Unexpected embedding shape: {embeddings.shape} vs ({len(chunks)}, {dimension})")

    if not np.isfinite(embeddings).all():
        raise RuntimeError("Embeddings contain NaN or Inf values.")

    save_npz_embeddings(embeddings, chunk_ids, output_path)

    metadata = {
        "model_name": model_name,
        "embedding_dimension": dimension,
        "num_chunks": len(chunks),
        "normalized": True,
        "similarity": "cosine",
        "source_chunks": str(chunks_path),
    }
    save_json(metadata, metadata_path)

    logger.info(f"Saved {embeddings.shape} vectors to {output_path}")
    logger.info(f"Saved metadata to {metadata_path}")
    return embeddings, chunk_ids
