"""
ChromaDB Initialization & Population Script.

Loads processed chunks.jsonl and final_embeddings.npz and indexes them
into the persistent ChromaDB vector store.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure repository root is on sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from ai.configs.settings import get_settings
from ai.retrieval.chroma_store import ChromaVectorStore, DEFAULT_COLLECTION_NAME
from ai.utils import load_jsonl, load_npz_embeddings, setup_logger

logger = setup_logger("init_chroma_db")


def initialize_chroma(reset: bool = True) -> int:
    """Index canonical clinical evidence corpus into ChromaDB."""
    settings = get_settings()
    chunks_path = settings.paths.chunks_file
    embeddings_path = settings.paths.embeddings_file

    if not chunks_path.exists():
        raise FileNotFoundError(f"Chunks file not found at {chunks_path}")
    if not embeddings_path.exists():
        raise FileNotFoundError(f"Embeddings file not found at {embeddings_path}")

    logger.info("Loading chunks from %s", chunks_path)
    chunks = load_jsonl(chunks_path)

    logger.info("Loading pre-computed embeddings from %s", embeddings_path)
    embeddings, chunk_ids = load_npz_embeddings(embeddings_path)

    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Chunk count ({len(chunks)}) does not match embeddings count ({len(embeddings)})."
        )

    store = ChromaVectorStore(persist_directory=settings.paths.chroma_db_dir)

    if reset:
        logger.info("Resetting collection '%s'...", DEFAULT_COLLECTION_NAME)
        store.reset_collection(DEFAULT_COLLECTION_NAME)

    indexed = store.index_chunks(
        chunks=chunks,
        embeddings=embeddings,
        collection_name=DEFAULT_COLLECTION_NAME,
        batch_size=100,
    )

    logger.info("Successfully populated ChromaDB with %d chunks.", indexed)

    # Verification query
    test_query_vector = embeddings[0]
    results = store.search_by_vector(
        query_vector=test_query_vector,
        top_k=3,
        collection_name=DEFAULT_COLLECTION_NAME,
    )

    logger.info("Verification query top-1 result:")
    if results:
        top = results[0]
        logger.info(
            "  Chunk ID: %s | Score: %.4f | Title: %s",
            top["chunk_id"],
            top["score"],
            top.get("section_title", "N/A"),
        )

    return indexed


if __name__ == "__main__":
    count = initialize_chroma(reset=True)
    print(f"ChromaDB populated with {count} documents.")
