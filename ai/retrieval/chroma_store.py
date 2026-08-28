"""
ChromaDB Vector Store Manager for medical-evidence-rag.

Provides persistent storage, cosine similarity search via HNSW,
metadata indexing, and seamless conversion between chunk objects and Chroma collections.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional
import numpy as np

import chromadb
from chromadb.config import Settings as ChromaSettings

from ai.configs.settings import get_settings

logger = logging.getLogger(__name__)

DEFAULT_COLLECTION_NAME = "medical_guidelines"


def _sanitize_metadata(meta: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """
    Ensure all metadata values conform to ChromaDB types (str, int, float, bool).
    Lists and dictionaries are serialized to JSON strings.
    """
    sanitized: dict[str, str | int | float | bool] = {}
    for k, v in meta.items():
        if v is None:
            continue
        if isinstance(v, (str, int, float, bool)):
            sanitized[k] = v
        elif isinstance(v, (list, dict)):
            sanitized[k] = json.dumps(v)
        else:
            sanitized[k] = str(v)
    return sanitized


def _reconstruct_chunk_dict(
    doc_id: str,
    text: str,
    metadata: dict[str, Any],
    distance: float,
    rank: int,
) -> dict[str, Any]:
    """
    Reconstruct the standardized chunk dictionary from ChromaDB query output.
    Cosine distance d is converted to Cosine similarity (1 - d).
    """
    chunk: dict[str, Any] = {
        "chunk_id": doc_id,
        "text": text,
        "rank": rank,
    }

    # Cosine distance in Chroma with 'cosine' space is 1 - cosine_similarity
    cosine_sim = float(1.0 - distance)
    # Clip to valid cosine range [-1.0, 1.0]
    cosine_sim = max(-1.0, min(1.0, cosine_sim))
    chunk["score"] = cosine_sim
    chunk["dense_score"] = cosine_sim

    # Restore metadata fields
    for k, v in metadata.items():
        if k in ("page_numbers", "recommendation_ids") and isinstance(v, str):
            try:
                chunk[k] = json.loads(v)
            except Exception:
                chunk[k] = [v] if v else []
        elif k in ("page_number", "section_number") and isinstance(v, str) and v.isdigit():
            chunk[k] = int(v)
        else:
            chunk[k] = v

    # Ensure required default fields exist
    if "document_id" not in chunk:
        chunk["document_id"] = chunk.get("chunk_id", "").split("_c")[0]
    if "document_name" not in chunk:
        chunk["document_name"] = chunk.get("document_id", "Clinical Guideline")
    if "organization" not in chunk:
        chunk["organization"] = "Official Guideline"
    if "source_url" not in chunk:
        chunk["source_url"] = ""
    if "content_type" not in chunk:
        chunk["content_type"] = "supporting"

    return chunk


class ChromaVectorStore:
    """
    Wrapper around persistent ChromaDB client for indexing and retrieving clinical evidence vectors.
    """

    def __init__(
        self,
        persist_directory: Path | str | None = None,
    ) -> None:
        settings = get_settings()
        self.persist_dir = Path(persist_directory or settings.paths.chroma_db_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )
        logger.info("ChromaVectorStore initialized at %s", self.persist_dir)

    def get_or_create_collection(
        self,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        space: str = "cosine",
    ) -> chromadb.Collection:
        """Get an existing collection or create a new one with specified distance metric."""
        return self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": space},
        )

    def collection_count(self, collection_name: str = DEFAULT_COLLECTION_NAME) -> int:
        """Return number of documents in collection."""
        try:
            col = self.client.get_collection(name=collection_name)
            return col.count()
        except Exception:
            return 0

    def index_chunks(
        self,
        chunks: list[dict[str, Any]],
        embeddings: np.ndarray | list[list[float]] | None = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        batch_size: int = 100,
    ) -> int:
        """
        Index chunks and their pre-computed embeddings into ChromaDB collection.
        """
        if not chunks:
            return 0

        col = self.get_or_create_collection(collection_name)

        if embeddings is not None:
            if isinstance(embeddings, np.ndarray):
                embeddings_list = embeddings.tolist()
            else:
                embeddings_list = embeddings
        else:
            embeddings_list = None

        total_chunks = len(chunks)
        indexed_count = 0

        for i in range(0, total_chunks, batch_size):
            batch_chunks = chunks[i : i + batch_size]
            batch_ids = [str(c["chunk_id"]) for c in batch_chunks]
            batch_docs = [str(c["text"]) for c in batch_chunks]
            batch_metas = []

            for c in batch_chunks:
                # Copy all fields except text and chunk_id as metadata
                meta = {k: v for k, v in c.items() if k not in ("text", "chunk_id")}
                batch_metas.append(_sanitize_metadata(meta))

            batch_embeds = (
                embeddings_list[i : i + batch_size] if embeddings_list is not None else None
            )

            col.upsert(
                ids=batch_ids,
                documents=batch_docs,
                metadatas=batch_metas,
                embeddings=batch_embeds,
            )
            indexed_count += len(batch_chunks)

        logger.info(
            "Indexed %d chunks into Chroma collection '%s'",
            indexed_count,
            collection_name,
        )
        return indexed_count

    def search_by_vector(
        self,
        query_vector: np.ndarray | list[float],
        top_k: int = 10,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        where: Optional[dict[str, Any]] = None,
    ) -> list[dict[str, Any]]:
        """
        Perform dense semantic search using query vector.
        """
        if isinstance(query_vector, np.ndarray):
            query_embed = query_vector.tolist()
        else:
            query_embed = query_vector

        col = self.get_or_create_collection(collection_name)
        count = col.count()
        if count == 0:
            return []

        actual_k = min(top_k, count)

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embed],
            "n_results": actual_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            query_kwargs["where"] = where

        results = col.query(**query_kwargs)

        out_chunks: list[dict[str, Any]] = []
        if not results or not results.get("ids") or not results["ids"][0]:
            return out_chunks

        ids = results["ids"][0]
        docs = results["documents"][0] if results.get("documents") else [""] * len(ids)
        metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(ids)
        distances = (
            results["distances"][0] if results.get("distances") else [0.0] * len(ids)
        )

        for rank, (doc_id, text, meta, dist) in enumerate(
            zip(ids, docs, metas, distances), start=1
        ):
            chunk_dict = _reconstruct_chunk_dict(
                doc_id=doc_id,
                text=text,
                metadata=meta or {},
                distance=dist,
                rank=rank,
            )
            out_chunks.append(chunk_dict)

        return out_chunks

    def reset_collection(self, collection_name: str = DEFAULT_COLLECTION_NAME) -> None:
        """Delete and recreate an empty collection."""
        try:
            self.client.delete_collection(name=collection_name)
        except Exception:
            pass
        self.get_or_create_collection(collection_name)
