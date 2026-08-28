"""
Hybrid Retriever: Dense BGE-M3 + Lexical BM25 V2 + Reciprocal Rank Fusion (RRF).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging
import numpy as np
from sentence_transformers import SentenceTransformer

from ai.configs.settings import get_settings
from ai.retrieval.bm25 import BM25Retriever, BM25RetrieverV2
from ai.retrieval.chroma_store import ChromaVectorStore, DEFAULT_COLLECTION_NAME
from ai.retrieval.rrf import reciprocal_rank_fusion
from ai.utils import load_jsonl, load_npz_embeddings

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Combines Dense semantic search (BGE-M3 via ChromaDB) and Lexical BM25 V2 using RRF.
    """

    def __init__(
        self,
        chunks_path: Path | str | None = None,
        embeddings_path: Path | str | None = None,
        model_name: str | None = None,
        bm25_version: int = 2,
        bm25_title_weight: float = 0.5,
        model: SentenceTransformer | None = None,
        chroma_dir: Path | str | None = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        use_chroma: bool = True,
    ) -> None:
        settings = get_settings()
        self.chunks_path = Path(chunks_path or settings.paths.chunks_file)
        self.embeddings_path = Path(embeddings_path or settings.paths.embeddings_file)
        self.model_name = model_name or settings.embeddings.model_name
        self.bm25_version = bm25_version
        self.bm25_title_weight = bm25_title_weight
        self.collection_name = collection_name
        self.use_chroma = use_chroma

        self.chunks = load_jsonl(self.chunks_path)
        self._validate_chunks()

        self.model = model

        # Lexical BM25 (V1 or V2)
        if bm25_version == 1:
            self.bm25 = BM25Retriever(self.chunks)
        elif bm25_version == 2:
            self.bm25 = BM25RetrieverV2(self.chunks, title_weight=bm25_title_weight)
        else:
            raise ValueError(f"Unknown bm25_version: {bm25_version}")

        # Dense Embeddings: Load from precomputed NPZ if available, else encode
        if self.embeddings_path.exists():
            self.embeddings, chunk_ids = load_npz_embeddings(self.embeddings_path)
            if len(chunk_ids) != len(self.chunks):
                raise ValueError("Embedding chunk count does not match chunks.jsonl.")
        elif self.model is not None:
            texts = [c["text"] for c in self.chunks]
            embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            self.embeddings = np.asarray(embeddings, dtype=np.float32)
        else:
            self.embeddings = None

        if self.embeddings is not None and (self.embeddings.ndim != 2 or not np.isfinite(self.embeddings).all()):
            raise ValueError("Corpus embeddings must be valid finite 2D array.")

        # ChromaDB setup
        self.chroma_dir = Path(chroma_dir or settings.paths.chroma_db_dir)
        self.chroma_store = ChromaVectorStore(persist_directory=self.chroma_dir)
        if self.chroma_store.collection_count(self.collection_name) == 0 and len(self.chunks) > 0 and self.embeddings is not None:
            self.chroma_store.index_chunks(
                chunks=self.chunks,
                embeddings=self.embeddings,
                collection_name=self.collection_name,
            )

    def _validate_chunks(self) -> None:
        ids = [chunk["chunk_id"] for chunk in self.chunks]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk IDs detected in corpus.")
        for chunk in self.chunks:
            for key in ("chunk_id", "document_id", "text"):
                if not chunk.get(key):
                    raise ValueError(f"Missing required chunk field: {key}")

    def dense_search(
        self,
        query: str,
        top_k: int = 10,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Dense semantic search using BGE-M3 via ChromaDB or fallback."""
        if top_k <= 0:
            raise ValueError("top_k must be > 0")
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if self.model is None:
            from ai.embeddings import EmbeddingModel
            if not hasattr(HybridRetriever, "_SHARED_MODEL") or HybridRetriever._SHARED_MODEL is None:
                try:
                    HybridRetriever._SHARED_MODEL = SentenceTransformer(self.model_name, device="cpu")
                except Exception:
                    snapshot_path = r"C:\Users\Nour Soft\.cache\huggingface\hub\models--BAAI--bge-m3\snapshots\5617a9f61b028005a4858fdac845db406aefb181"
                    try:
                        HybridRetriever._SHARED_MODEL = SentenceTransformer(snapshot_path, device="cpu")
                    except Exception as e:
                        logger.warning(f"Could not load {self.model_name}: {e}")
                        HybridRetriever._SHARED_MODEL = None
            self.model = HybridRetriever._SHARED_MODEL

        if self.model is not None:
            query_embedding = self.model.encode(query, normalize_embeddings=True)
            query_embedding = np.asarray(query_embedding, dtype=np.float32)
        else:
            query_embedding = None

        if query_embedding is None:
            return []

        if self.use_chroma:
            try:
                chroma_results = self.chroma_store.search_by_vector(
                    query_vector=query_embedding,
                    top_k=top_k,
                    collection_name=self.collection_name,
                    where=where,
                )
                if chroma_results:
                    return chroma_results
            except Exception:
                pass

        if self.embeddings is None:
            return []

        scores = self.embeddings @ query_embedding
        ranking = np.argsort(-scores)[:top_k]

        results: list[dict[str, Any]] = []
        for rank, idx in enumerate(ranking, start=1):
            idx = int(idx)
            item = dict(self.chunks[idx])
            item["rank"] = rank
            item["score"] = float(scores[idx])
            item["dense_score"] = float(scores[idx])
            results.append(item)
        return results


    def bm25_search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        """BM25 lexical search."""
        return self.bm25.search(query, top_k=top_k)

    def hybrid_search(
        self,
        query: str,
        dense_top_k: int = 10,
        bm25_top_k: int = 10,
        rrf_k: int = 60,
        candidate_top_k: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Hybrid retrieval combining Dense and BM25 rankings via Reciprocal Rank Fusion.
        """
        dense = self.dense_search(query, top_k=dense_top_k)
        lexical = self.bm25_search(query, top_k=bm25_top_k)

        fused = reciprocal_rank_fusion(
            [dense, lexical],
            rrf_k=rrf_k,
            top_k=candidate_top_k,
        )

        dense_ranks = {item["chunk_id"]: item["rank"] for item in dense}
        bm25_ranks = {item["chunk_id"]: item["rank"] for item in lexical}

        for item in fused:
            cid = item["chunk_id"]
            item["dense_rank"] = dense_ranks.get(cid)
            item["bm25_rank"] = bm25_ranks.get(cid)
            item["retrieval_sources"] = []
            if cid in dense_ranks:
                item["retrieval_sources"].append("dense")
            if cid in bm25_ranks:
                item["retrieval_sources"].append("bm25")

        return fused