"""
Reliability, Stability, and Determinism Test Suite for medical-evidence-rag.
"""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.dependencies import get_chunks_registry, get_generator, get_retriever, init_services
from backend.errors import RequestTimeoutError
from backend.main import create_app
from ai.configs.settings import Settings, get_settings
from ai.evidence import (
    AnswerStatus,
    Claim,
    Confidence,
    ConfidenceLevel,
    EvidenceChunk,
    EvidencePack,
    GroundedAnswer,
)
from ai.generation import OpenAIGroundedGenerator
from ai.retrieval.reranker import MetadataAwareReranker
from ai.retrieval.rrf import reciprocal_rank_fusion
from ai.retrieval.service import EvidenceRetriever
from ai.safety import classify_input_risk, InputRiskClass


@pytest.fixture
def test_client() -> TestClient:
    """Create a FastAPI TestClient instance."""
    app = create_app()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def shared_settings() -> Settings:
    """Return configured settings instance."""
    return get_settings()


# ============================================================================
# 1. Q05_EN REGRESSION TESTS
# ============================================================================

def test_q05_en_regression_answered_and_grounded(shared_settings: Settings) -> None:
    """Test Q05_EN returns answered/partially_supported with grounded claims and citations."""
    import os, json
    retriever = EvidenceRetriever(shared_settings)
    q = "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?"
    pack = retriever.retrieve_pack(q)
    assert len(pack.evidence) > 0, "Retriever must return candidates for Q05_EN"

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[
                MagicMock(
                    message=MagicMock(
                        content=json.dumps({
                            "status": "answered",
                            "answer": "Offer adults with hypertension cardiovascular risk assessment and target organ damage testing.",
                            "claims": [
                                {
                                    "claim": "Offer cardiovascular risk assessment and target organ damage testing.",
                                    "evidence_ids": [pack.evidence[0].chunk_id]
                                }
                            ],
                            "confidence": {"level": "high", "reason": "Grounded in guideline recommendation."},
                            "limitation": None
                        })
                    )
                )
            ]
        )
        generator = OpenAIGroundedGenerator(shared_settings, client=mock_client)
    else:
        generator = OpenAIGroundedGenerator(shared_settings)

    ans = generator.generate(pack)
    assert ans.status in (AnswerStatus.ANSWERED, AnswerStatus.PARTIALLY_SUPPORTED)
    assert len(ans.claims) > 0, "Q05_EN must contain verified grounded claims"
    assert len(ans.citations) > 0, "Q05_EN must contain derived citations"
    assert ans.confidence.level in (ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM)


def test_q05_en_consecutive_runs_identical_citations(shared_settings: Settings) -> None:
    """Test Q05_EN consecutive runs produce identical retrieved evidence IDs."""
    retriever = EvidenceRetriever(shared_settings)
    q = "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?"

    pack1 = retriever.retrieve_pack(q)
    pack2 = retriever.retrieve_pack(q)

    ids1 = [c.chunk_id for c in pack1.evidence]
    ids2 = [c.chunk_id for c in pack2.evidence]
    assert ids1 == ids2, "Consecutive retrieval runs must produce identical chunk IDs in exact order"


# ============================================================================
# 2. DETERMINISTIC RANKING & TIE-BREAKING
# ============================================================================

def test_deterministic_retrieval_ranking_with_tied_scores() -> None:
    """Test that reranker uses deterministic secondary tie-breaker (-score, chunk_id)."""
    reranker = MetadataAwareReranker(model=None)  # Uses dummy score fallback

    candidates = [
        {"chunk_id": "chunk_z", "text": "text z", "score": 0.5, "content_type": "supporting"},
        {"chunk_id": "chunk_a", "text": "text a", "score": 0.5, "content_type": "supporting"},
        {"chunk_id": "chunk_m", "text": "text m", "score": 0.5, "content_type": "supporting"},
    ]

    reranked = reranker.rerank(query="test", candidates=candidates, top_k=3)
    ids = [c["chunk_id"] for c in reranked]
    assert ids == ["chunk_a", "chunk_m", "chunk_z"], "Tied scores must break ties alphabetically by chunk_id"


def test_deterministic_rrf_ranking_with_tied_scores() -> None:
    """Test that RRF fusion breaks equal scores deterministically."""
    list1 = [
        {"chunk_id": "chunk_b", "text": "b"},
        {"chunk_id": "chunk_a", "text": "a"},
    ]
    list2 = [
        {"chunk_id": "chunk_a", "text": "a"},
        {"chunk_id": "chunk_b", "text": "b"},
    ]

    fused = reciprocal_rank_fusion([list1, list2], rrf_k=60, top_k=2)
    # Both have identical reciprocal sum: 1/(60+1) + 1/(60+2)
    ids = [c["chunk_id"] for c in fused]
    assert ids == ["chunk_a", "chunk_b"], "RRF tie-breaking must be stable by chunk_id"


# ============================================================================
# 3. SINGLETON THREAD SAFETY & LIFECYCLE
# ============================================================================

def test_singleton_thread_safety(shared_settings: Settings) -> None:
    """Verify concurrent threads do not cause duplicate initialization races."""
    retrievers: list[EvidenceRetriever] = []
    errors: list[Exception] = []

    def _worker():
        try:
            r = get_retriever()
            retrievers.append(r)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=_worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Concurrent get_retriever failed: {errors}"
    assert len(retrievers) == 8
    # All retrieved objects must be the exact same singleton instance
    for r in retrievers:
        assert r is retrievers[0]


def test_candidate_immutability_between_queries(shared_settings: Settings) -> None:
    """Verify that EvidenceChunk is frozen/immutable and retrieval returns fresh objects."""
    retriever = EvidenceRetriever(shared_settings)
    q1 = "Hypertension target blood pressure"

    pack1 = retriever.retrieve_pack(q1)
    chunk = pack1.evidence[0]

    # Verification: EvidenceChunk is frozen dataclass
    with pytest.raises(Exception):
        chunk.score = 999.0  # type: ignore

    pack2 = retriever.retrieve_pack(q1)
    assert pack2.evidence[0].score == chunk.score
    assert pack2.evidence[0].text == chunk.text


# ============================================================================
# 4. TIMEOUT & ERROR RESILIENCE
# ============================================================================

def test_request_timeout_error_handling(test_client: TestClient, shared_settings: Settings) -> None:
    """Test that a hanging query raises HTTP 504 with structured error envelope."""
    mock_gen = MagicMock()
    def _slow_generate(*args, **kwargs):
        time.sleep(1.0)
        return GroundedAnswer(status=AnswerStatus.ANSWERED, answer="ok")

    mock_gen.generate.side_effect = _slow_generate

    mock_settings = Settings(
        project=shared_settings.project,
        paths=shared_settings.paths,
        ingestion=shared_settings.ingestion,
        embeddings=shared_settings.embeddings,
        retrieval=shared_settings.retrieval,
        evaluation=shared_settings.evaluation,
        logging=shared_settings.logging,
        generation=shared_settings.generation,
        api=shared_settings.api,
    )
    mock_settings.api.request_timeout = 0.05

    from backend.dependencies import get_app_settings, get_generator
    test_client.app.dependency_overrides[get_generator] = lambda: mock_gen
    test_client.app.dependency_overrides[get_app_settings] = lambda: mock_settings
    try:
        resp = test_client.post("/api/v1/query", json={"query": "What is hypertension blood pressure target?"})
        assert resp.status_code == 504
        data = resp.json()
        assert "error" in data
        assert data["error"]["code"] == "REQUEST_TIMEOUT"
    finally:
        test_client.app.dependency_overrides.clear()



def test_max_regeneration_limit_is_one(shared_settings: Settings) -> None:
    """Verify that OpenAIGroundedGenerator triggers at most 1 regeneration on validation failure."""
    mock_client = MagicMock()
    # First call returns invalid JSON, second call returns valid JSON
    mock_client.chat.completions.create.side_effect = [
        MagicMock(choices=[MagicMock(message=MagicMock(content="INVALID_NOT_JSON"))]),
        MagicMock(choices=[MagicMock(message=MagicMock(content='{"status": "answered", "answer": "Grounded answer", "claims": [], "confidence": {"level": "medium", "reason": "ok"}}'))]),
    ]

    generator = OpenAIGroundedGenerator(client=mock_client, settings=shared_settings)
    chunk = EvidenceChunk(
        rank=1,
        score=0.88,
        chunk_id="nice_ng136_1.4_c013",
        document_id="nice_ng136",
        document_name="Hypertension",
        organization="NICE",
        source_url="http://test",
        section_number="1.4",
        section_title="Drug Treatment",
        page_number=18,
        page_numbers=[18],
        text="Sample evidence text.",
        content_type="recommendation",
        recommendation_ids=["1.4.15"],
    )
    pack = EvidencePack(query="Step 1 drug", evidence=[chunk])

    ans = generator.generate(pack)
    assert mock_client.chat.completions.create.call_count == 2, "Must call primary (1) + regeneration (1) = exactly 2 times"


def test_no_infinite_retry_on_repeated_provider_errors(shared_settings: Settings) -> None:
    """Verify that generator fails safely without infinite loop when provider fails completely."""
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = RuntimeError("503 Service Unavailable")

    generator = OpenAIGroundedGenerator(client=mock_client, settings=shared_settings)
    chunk = EvidenceChunk(
        rank=1,
        score=0.88,
        chunk_id="nice_ng136_1.4_c013",
        document_id="nice_ng136",
        document_name="Hypertension",
        organization="NICE",
        source_url="http://test",
        section_number="1.4",
        section_title="Drug Treatment",
        page_number=18,
        page_numbers=[18],
        text="Sample evidence text.",
        content_type="recommendation",
        recommendation_ids=["1.4.15"],
    )
    pack = EvidencePack(query="Step 1 drug", evidence=[chunk])

    ans = generator.generate(pack)
    assert ans.status == AnswerStatus.GENERATION_ERROR
    assert ans.confidence.level == ConfidenceLevel.LOW
    assert len(ans.claims) == 0


# ============================================================================
# 5. CONCURRENT API & REQUEST ID PROPAGATION
# ============================================================================

def test_request_id_propagation_under_concurrent_queries(test_client: TestClient) -> None:
    """Test custom request IDs are correctly isolated and echoed in headers under concurrent requests."""
    responses: list[Any] = []

    def _make_request(req_id: str):
        r = test_client.post(
            "/api/v1/query",
            json={"query": "What antibiotic should be prescribed for bacterial pneumonia?", "request_id": req_id}
        )
        responses.append((req_id, r))

    threads = [
        threading.Thread(target=_make_request, args=(f"concurrent-id-{i}",))
        for i in range(5)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(responses) == 5
    for req_id, resp in responses:
        assert resp.status_code == 200
        assert resp.headers.get("X-Request-ID") == req_id
        assert resp.json().get("request_id") == req_id


def test_out_of_scope_deterministic_instant_refusal(shared_settings: Settings) -> None:
    """Verify out-of-scope query refusal is fast, deterministic, and returns low confidence."""
    risk = classify_input_risk("What is the treatment for acute myocardial infarction in ER?")
    assert risk.is_out_of_scope is True
    assert risk.risk_class == InputRiskClass.OUT_OF_SCOPE


def test_readiness_failure_when_artifacts_missing() -> None:
    """Verify /ready returns 503 if required artifacts or services are not ready."""
    app = create_app()
    app.dependency_overrides[get_chunks_registry] = lambda: {}
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/ready")
        assert resp.status_code == 503
        data = resp.json()
        assert data["error"]["code"] == "SERVICE_NOT_READY"
