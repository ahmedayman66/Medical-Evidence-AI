"""
Custom Tenant Corpus Ingestion and Isolated Indexing Engine.

Enables healthcare organizations to upload private clinical protocols and guidelines,
generating isolated vector indexes and traceable evidence chunks with full tenant separation.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from pathlib import Path
from typing import Any
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from ai.configs.settings import PROJECT_ROOT, get_settings
from ai.ingestion.clean import clean_text
from ai.utils import ensure_dir, save_jsonl

logger = logging.getLogger(__name__)


def ingest_custom_document(
    organization_id: str,
    corpus_id: str,
    filename: str,
    file_bytes: bytes,
    embedding_model: SentenceTransformer | None = None,
) -> dict[str, Any]:
    """
    Ingest, clean, chunk, and embed a tenant-uploaded document in an isolated corpus directory.
    """
    settings = get_settings()
    tenant_corpus_dir = PROJECT_ROOT / "data" / "processed" / "tenants" / organization_id / corpus_id
    ensure_dir(tenant_corpus_dir / "raw")

    # 1. Save uploaded file to tenant raw storage
    saved_file_path = tenant_corpus_dir / "raw" / filename
    with open(saved_file_path, "wb") as f:
        f.write(file_bytes)

    # 2. Extract text from PDF / TXT
    pages_text: list[dict[str, Any]] = []
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(saved_file_path)
        for idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            clean = clean_text(raw, document_id=corpus_id)
            if clean.strip():
                pages_text.append({"page_number": idx, "text": clean})
    else:
        raw_text = file_bytes.decode("utf-8", errors="ignore")
        clean = clean_text(raw_text, document_id=corpus_id)
        pages_text.append({"page_number": 1, "text": clean})

    # 3. Build section-aware chunks
    chunks: list[dict[str, Any]] = []
    chunk_index = 1
    for page in pages_text:
        # Simple paragraph-based packing for uploaded docs
        paragraphs = [p.strip() for p in page["text"].split("\n\n") if len(p.strip()) > 40]
        current_chunk_words: list[str] = []
        current_chunk_len = 0

        for para in paragraphs:
            para_words = para.split()
            if current_chunk_len + len(para_words) > 600 and current_chunk_words:
                chunk_text = " ".join(current_chunk_words)
                chunk_id = f"{corpus_id}_c{chunk_index:03d}"
                chunks.append({
                    "chunk_id": chunk_id,
                    "document_id": corpus_id,
                    "document_name": filename.replace(".pdf", "").replace("_", " ").title(),
                    "organization": organization_id,
                    "source_url": f"local://tenant/{organization_id}/{filename}",
                    "section_number": None,
                    "section_title": "Hospital Protocol / Guideline",
                    "text": chunk_text,
                    "page_number": page["page_number"],
                    "page_numbers": [page["page_number"]],
                    "recommendation_ids": [],
                    "content_type": "supporting",
                })
                chunk_index += 1
                current_chunk_words = para_words
                current_chunk_len = len(para_words)
            else:
                current_chunk_words.extend(para_words)
                current_chunk_len += len(para_words)

        if current_chunk_words:
            chunk_text = " ".join(current_chunk_words)
            chunk_id = f"{corpus_id}_c{chunk_index:03d}"
            chunks.append({
                "chunk_id": chunk_id,
                "document_id": corpus_id,
                "document_name": filename.replace(".pdf", "").replace("_", " ").title(),
                "organization": organization_id,
                "source_url": f"local://tenant/{organization_id}/{filename}",
                "section_number": None,
                "section_title": "Hospital Protocol / Guideline",
                "text": chunk_text,
                "page_number": page["page_number"],
                "page_numbers": [page["page_number"]],
                "recommendation_ids": [],
                "content_type": "supporting",
            })
            chunk_index += 1

    # 4. Save chunks JSONL
    chunks_file = tenant_corpus_dir / "chunks.jsonl"
    save_jsonl(chunks, chunks_file)

    # 5. Generate and save embeddings
    if embedding_model is None:
        embedding_model = SentenceTransformer(settings.embeddings.model_name)

    texts = [c["text"] for c in chunks]
    embeddings_arr = None
    if texts:
        embeddings = embedding_model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        embeddings_arr = np.asarray(embeddings, dtype=np.float32)
        chunk_ids_arr = np.asarray([c["chunk_id"] for c in chunks], dtype=object)
        np.savez_compressed(
            tenant_corpus_dir / "embeddings.npz",
            embeddings=embeddings_arr,
            chunk_ids=chunk_ids_arr,
        )

        # 6. Index into ChromaDB
        try:
            from ai.retrieval.chroma_store import ChromaVectorStore
            store = ChromaVectorStore(persist_directory=settings.paths.chroma_db_dir)
            tenant_collection = f"tenant_{organization_id}"
            store.index_chunks(
                chunks=chunks,
                embeddings=embeddings_arr,
                collection_name=tenant_collection,
            )
            logger.info("Indexed %d custom chunks into Chroma collection '%s'", len(chunks), tenant_collection)
        except Exception as e:
            logger.warning("Failed to index into ChromaDB: %s", e)

    logger.info("Successfully ingested %d chunks for tenant %s corpus %s", len(chunks), organization_id, corpus_id)

    return {
        "organization_id": organization_id,
        "corpus_id": corpus_id,
        "filename": filename,
        "chunk_count": len(chunks),
        "status": "ready",
        "chunks_path": str(chunks_file),
    }

