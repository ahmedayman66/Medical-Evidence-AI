"""
FastAPI Dependencies and Singleton Service Lifecycle Manager.
Ensures heavy models (BGE-M3, Reranker, OpenAI client) are initialized ONCE.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import threading
from ai.configs.settings import Settings, get_settings
from ai.generation import OpenAIGroundedGenerator
from ai.retrieval.service import EvidenceRetriever

logger = logging.getLogger(__name__)

# Module-level singletons protected by lock
_init_lock = threading.Lock()
_retriever: EvidenceRetriever | None = None
_generator: OpenAIGroundedGenerator | None = None
_chunks_map: dict[str, dict[str, Any]] | None = None
_settings: Settings | None = None


def init_services(settings: Settings | None = None) -> None:
    """
    Initialize all core services during application startup.
    Loads retrieval models, cross-encoder reranker, generator client, and chunk registry once.
    Thread-safe to prevent concurrent initialization race conditions.
    """
    global _retriever, _generator, _chunks_map, _settings

    with _init_lock:
        _settings = settings or get_settings()
        logger.info("Initializing medical-evidence-rag services...")

        # 1. Initialize EvidenceRetriever singleton (loads BGE-M3 and reranker once)
        if _retriever is None:
            logger.info("Loading EvidenceRetriever (Dense BGE-M3 + BM25 V2 + RRF + Metadata-Aware Cross-Encoder)...")
            _retriever = EvidenceRetriever(_settings)

        # 2. Initialize OpenAIGroundedGenerator singleton
        if _generator is None:
            logger.info("Initializing OpenAIGroundedGenerator (model: %s)...", _settings.generation.model_name)
            _generator = OpenAIGroundedGenerator(_settings)

        # 3. Load official chunks index map for traceable evidence lookup
        if _chunks_map is None:
            chunks_file = _settings.paths.chunks_file
            logger.info("Loading official chunks index from %s...", chunks_file)
            _chunks_map = {}
            if chunks_file.exists():
                with open(chunks_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            item = json.loads(line)
                            _chunks_map[item["chunk_id"]] = item
                logger.info("Loaded %d official evidence chunks into registry.", len(_chunks_map))
            else:
                logger.warning("Official chunks file %s not found during startup!", chunks_file)

        logger.info("Service initialization complete. System ready for requests.")


def get_app_settings() -> Settings:
    """Dependency: Return application settings."""
    global _settings
    if _settings is None:
        _settings = get_settings()
    return _settings


def get_retriever() -> EvidenceRetriever:
    """Dependency: Return cached EvidenceRetriever singleton without reloading."""
    global _retriever
    if _retriever is None:
        init_services()
    assert _retriever is not None
    return _retriever


def get_generator() -> OpenAIGroundedGenerator:
    """Dependency: Return cached OpenAIGroundedGenerator singleton without reloading."""
    global _generator
    if _generator is None:
        init_services()
    assert _generator is not None
    return _generator


def get_chunks_registry() -> dict[str, dict[str, Any]]:
    """Dependency: Return cached official chunks registry."""
    global _chunks_map
    if _chunks_map is None:
        init_services()
    assert _chunks_map is not None
    return _chunks_map
