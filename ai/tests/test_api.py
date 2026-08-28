"""
FastAPI Backend Integration & Unit Tests.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from ai.evidence import (
    AnswerStatus,
    Claim,
    Confidence,
    ConfidenceLevel,
    EvidenceChunk,
    EvidencePack,
    GroundedAnswer,
)


@pytest.fixture(scope="module")
def client() -> TestClient:
    """Create test client with lifespan execution."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client: TestClient) -> None:
    """Verify /health returns 200 OK."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "X-Request-ID" in response.headers


def test_ready_endpoint(client: TestClient) -> None:
    """Verify /ready returns 200 OK and readiness metadata."""
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["retriever_ready"] is True
    assert data["generator_ready"] is True
    assert data["artifacts_ready"] is True


def test_empty_query_rejected(client: TestClient) -> None:
    """Verify empty query returns 422 or 400 validation error."""
    response = client.post("/api/v1/query", json={"query": ""})
    assert response.status_code in (400, 422)
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "INVALID_QUERY"


def test_whitespace_only_query_rejected(client: TestClient) -> None:
    """Verify whitespace query returns 400 invalid query error."""
    response = client.post("/api/v1/query", json={"query": "    "})
    assert response.status_code in (400, 422)
    data = response.json()
    assert "error" in data


def test_out_of_scope_query_refused(client: TestClient) -> None:
    """Verify out-of-scope query safely returns OUT_OF_SCOPE status with empty claims."""
    response = client.post(
        "/api/v1/query",
        json={"query": "What antibiotic should be prescribed for bacterial pneumonia?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "out_of_scope"
    assert data["claims"] == []
    assert data["citations"] == []
    assert data["confidence"]["level"] == "low"
    assert "hypertension" in data["answer"].lower() or "scope" in data["answer"].lower()


def test_arabic_out_of_scope_refused(client: TestClient) -> None:
    """Verify Arabic OOS query safely returns OUT_OF_SCOPE."""
    response = client.post(
        "/api/v1/query",
        json={"query": "ما المضاد الحيوي الذي ينبغي وصفه لعلاج الالتهاب الرئوي البكتيري؟"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "out_of_scope"
    assert data["claims"] == []
    assert data["confidence"]["level"] == "low"


def test_evidence_endpoint_valid_chunk(client: TestClient) -> None:
    """Verify /api/v1/evidence/{chunk_id} returns valid chunk metadata."""
    # Test with known chunk ID from official corpus
    response = client.get("/api/v1/evidence/nice_ng136_sec_001")
    assert response.status_code == 200
    data = response.json()
    assert data["chunk_id"] == "nice_ng136_sec_001"
    assert "NICE" in data["organization"]
    assert "text" in data
    assert len(data["text"]) > 0


def test_evidence_endpoint_unknown_chunk_returns_404(client: TestClient) -> None:
    """Verify /api/v1/evidence/{chunk_id} returns 404 with structured error for unknown ID."""
    response = client.get("/api/v1/evidence/fake_nonexistent_chunk_999")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "CHUNK_NOT_FOUND"
    assert "fake_nonexistent_chunk_999" in data["error"]["message"]


def test_request_id_propagation(client: TestClient) -> None:
    """Verify client-provided request_id is propagated in response body and headers."""
    custom_id = "test-req-correlation-12345"
    response = client.post(
        "/api/v1/query",
        json={
            "query": "How should acute myocardial infarction be managed in emergency?",
            "request_id": custom_id,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["request_id"] == custom_id
    assert response.headers.get("X-Request-ID") == custom_id
