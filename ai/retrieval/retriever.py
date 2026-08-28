"""
Dense semantic retriever using BAAI/bge-m3 cosine similarity.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
from sentence_transformers import SentenceTransformer

from ai.configs.settings import get_settings
from ai.retrieval.chroma_store import ChromaVectorStore, DEFAULT_COLLECTION_NAME
from ai.utils import load_jsonl, load_npz_embeddings


class DenseRetriever:
    """
    Dense semantic retriever using BGE-M3 normalized embeddings powered by ChromaDB.
    Maintains backward compatibility with NumPy array dot-product search.
    """

    def __init__(
        self,
        embeddings_path: Path | str | None = None,
        chunks_path: Path | str | None = None,
        model_name: str | None = None,
        model: SentenceTransformer | None = None,
        chroma_dir: Path | str | None = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        use_chroma: bool = True,
    ) -> None:
        settings = get_settings()
        self.embeddings_path = Path(embeddings_path or settings.paths.embeddings_file)
        self.chunks_path = Path(chunks_path or settings.paths.chunks_file)
        self.model_name = model_name or settings.embeddings.model_name
        self.collection_name = collection_name
        self.use_chroma = use_chroma

        self.model = model

        self._load_embeddings()
        self._load_chunks()
        self._validate_mapping()

        # Initialize ChromaDB store
        self.chroma_dir = Path(chroma_dir or settings.paths.chroma_db_dir)
        self.chroma_store = ChromaVectorStore(persist_directory=self.chroma_dir)
        self._ensure_chroma_indexed()

    def _ensure_chroma_indexed(self) -> None:
        """Ensure the ChromaDB collection is populated with current chunks."""
        count = self.chroma_store.collection_count(self.collection_name)
        if count == 0 and len(self.chunks) > 0:
            self.chroma_store.index_chunks(
                chunks=self.chunks,
                embeddings=self.embeddings,
                collection_name=self.collection_name,
            )

    def _load_embeddings(self) -> None:
        self.embeddings, self.embedding_chunk_ids = load_npz_embeddings(self.embeddings_path)

        if self.embeddings.ndim != 2:
            raise ValueError("Embeddings must be a 2D matrix.")

        if not np.isfinite(self.embeddings).all():
            raise ValueError("Embeddings contain NaN or Inf values.")

    def _load_chunks(self) -> None:
        self.chunks = load_jsonl(self.chunks_path)

    def _validate_mapping(self) -> None:
        chunk_ids = [chunk["chunk_id"] for chunk in self.chunks]

        if len(chunk_ids) != len(self.embedding_chunk_ids):
            raise ValueError(
                f"Chunk count ({len(chunk_ids)}) does not match embeddings count ({len(self.embedding_chunk_ids)})."
            )

        if chunk_ids != self.embedding_chunk_ids:
            raise ValueError("Chunk ID ordering in chunks.jsonl does not match final_embeddings.npz.")

        if self.embeddings.shape[0] != len(self.chunks):
            raise ValueError("Embedding matrix row count does not match chunk count.")

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single clinical search query into a unit-normalized float32 vector."""
        if not query or not query.strip():
            raise ValueError("Query string cannot be empty.")
        if self.model is None:
            self.model = SentenceTransformer(self.model_name)
        vector = self.model.encode(query, normalize_embeddings=True)
        return np.asarray(vector, dtype=np.float32)

    def search(
        self,
        query: str,
        top_k: int = 10,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve top_k semantic matches for a query using ChromaDB (or NumPy fallback).
        Returns list of chunks with 'rank' (1-indexed) and 'score' (cosine similarity).
        """
        if top_k <= 0:
            raise ValueError("top_k must be > 0.")

        query_vector = self.encode_query(query)

        if self.use_chroma:
            try:
                chroma_results = self.chroma_store.search_by_vector(
                    query_vector=query_vector,
                    top_k=top_k,
                    collection_name=self.collection_name,
                    where=where,
                )
                if chroma_results:
                    return chroma_results
            except Exception:
                pass

        # Fallback to NumPy exact cosine similarity
        scores = self.embeddings @ query_vector
        ranking = np.argsort(-scores)[:top_k]

        results: list[dict[str, Any]] = []
        for rank, index in enumerate(ranking, start=1):
            idx = int(index)
            chunk = dict(self.chunks[idx])
            chunk["rank"] = rank
            chunk["score"] = float(scores[idx])
            chunk["dense_score"] = float(scores[idx])
            results.append(chunk)

        return results