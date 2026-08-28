"""
Pytest configuration and session-scoped fixtures for medical-evidence-rag.
"""

import sys
from pathlib import Path
import pytest
from sentence_transformers import SentenceTransformer

# Ensure repository root is on sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))



from ai.configs.settings import get_settings
from ai.retrieval.retriever import DenseRetriever
from ai.retrieval.hybrid_retriever import HybridRetriever
from ai.retrieval.reranker import CrossEncoderReranker, MetadataAwareReranker
from ai.retrieval.service import EvidenceRetriever


@pytest.fixture(scope="session")
def session_settings():
    return get_settings()


@pytest.fixture(scope="session")
def shared_embedding_model(session_settings):
    return SentenceTransformer(session_settings.embeddings.model_name)


@pytest.fixture(scope="session")
def shared_dense_retriever(session_settings, shared_embedding_model):
    return DenseRetriever(
        embeddings_path=session_settings.paths.embeddings_file,
        chunks_path=session_settings.paths.chunks_file,
        model_name=session_settings.embeddings.model_name,
        model=shared_embedding_model,
    )


@pytest.fixture(scope="session")
def shared_hybrid_retriever(session_settings, shared_embedding_model):
    return HybridRetriever(
        chunks_path=session_settings.paths.chunks_file,
        embeddings_path=session_settings.paths.embeddings_file,
        model_name=session_settings.embeddings.model_name,
        bm25_version=session_settings.retrieval.bm25.version,
        bm25_title_weight=session_settings.retrieval.bm25.title_weight,
        model=shared_embedding_model,
    )


@pytest.fixture(scope="session")
def shared_cross_encoder(session_settings):
    return CrossEncoderReranker(
        model_name=session_settings.retrieval.reranker.model_name,
        metadata_aware=False,
    )


@pytest.fixture(scope="session")
def shared_metadata_reranker(session_settings, shared_cross_encoder):
    return MetadataAwareReranker(
        model_name=session_settings.retrieval.reranker.model_name,
        recommendation_boost=session_settings.retrieval.reranker.recommendation_boost,
        model=shared_cross_encoder.model,
    )


@pytest.fixture(scope="session")
def shared_evidence_retriever(session_settings, shared_hybrid_retriever, shared_metadata_reranker):
    return EvidenceRetriever(
        settings=session_settings,
        hybrid_retriever=shared_hybrid_retriever,
        reranker=shared_metadata_reranker,
    )
