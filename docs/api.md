# Medical Evidence RAG — REST API Specification

**Version**: `1.0.0` (Day 5 Production API)  
**Base URL**: `http://localhost:8000`  
**Protocol**: HTTP/1.1 & HTTP/2 with JSON payloads

---

## 1. Overview

The Medical Evidence RAG API provides evidence-grounded clinical decision support for adult primary hypertension guidelines ([NICE NG136](https://www.nice.org.uk/guidance/ng136) and [WHO 2021 Guideline](https://www.who.int/publications/i/item/9789240033986)).

### Key Architectural Properties
- **Persistent Service Lifespan**: Heavy neural models ([BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) and [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3)) are loaded **once** during startup and reused across requests.
- **Traceable Provenance**: Every clinical claim links directly to immutable, official evidence chunk IDs.
- **Backend-Derived Citations**: Citations are derived exclusively from verified retrieved evidence chunk metadata, preventing LLM citation fabrication.
- **Multi-Stage Safety Guardrails**: Input scope classification (Refusal for acute emergencies/non-HTN), retrieval sufficiency gating, factual claim support verification, and calibrated confidence blocking.
- **Bilingual**: Full native support for English and Arabic clinical queries.

---

## 2. Global Headers & Correlation

### Request Headers
| Header | Type | Required | Description |
|---|---|---|---|
| `Content-Type` | `string` | Yes | `application/json` |
| `X-Request-ID` | `string` | No | Client-supplied correlation UUID. If omitted, the server generates one. |

### Response Headers
| Header | Type | Description |
|---|---|---|
| `X-Request-ID` | `string` | Correlation UUID for distributed tracing and log lookup. |
| `X-Response-Time-MS` | `string` | Total end-to-end request processing time in milliseconds. |

---

## 3. Endpoints

### 3.1 Health Check (`GET /health`)
Basic liveness probe to verify that the FastAPI process is active and accepting connections.

**Request**:
```http
GET /health HTTP/1.1
Host: localhost:8000
```

**Response (`200 OK`)**:
```json
{
  "status": "ok"
}
```

---

### 3.2 Readiness Probe (`GET /ready`)
Verifies that all underlying assets (official chunks, normalized vector embeddings, retrieval pipeline singletons, and generation clients) are loaded and ready to serve queries.

**Request**:
```http
GET /ready HTTP/1.1
Host: localhost:8000
```

**Response (`200 OK`)**:
```json
{
  "status": "ready",
  "retriever_ready": true,
  "generator_ready": true,
  "artifacts_ready": true,
  "version": "1.0.0"
}
```

**Error Response (`503 Service Unavailable`)**:
```json
{
  "error": {
    "code": "SERVICE_NOT_READY",
    "message": "Service components or data artifacts are not fully initialized.",
    "request_id": "7b8f9e01-44ab-49cd-90f1-1a2b3c4d5e6f"
  }
}
```

---

### 3.3 Clinical Evidence Query (`POST /api/v1/query`)
Executes the full grounded clinical reasoning pipeline.

**Request Body**:
```json
{
  "query": "What is the recommended first-line antihypertensive medication for an adult under 55 without diabetes according to NICE?",
  "request_id": "optional-custom-client-id-123"
}
```

**Response (`200 OK`)**:
```json
{
  "request_id": "optional-custom-client-id-123",
  "status": "answered",
  "answer": "For adults under 55 with hypertension who do not have type 2 diabetes and are not of Black African or African-Caribbean family origin, NICE recommends offering an ACE inhibitor (ACEi) or an angiotensin receptor blocker (ARB) as Step 1 first-line treatment. If an ACE inhibitor is not tolerated, an ARB should be offered.",
  "claims": [
    {
      "claim": "NICE recommends an ACE inhibitor or an ARB as Step 1 antihypertensive treatment for adults aged under 55 who do not have type 2 diabetes and are not of Black African or African-Caribbean family origin.",
      "evidence_ids": [
        "nice_ng136_1.4_c013"
      ]
    },
    {
      "claim": "If an ACE inhibitor is not tolerated, an ARB should be offered.",
      "evidence_ids": [
        "nice_ng136_1.4_c013"
      ]
    }
  ],
  "citations": [
    {
      "evidence_id": "nice_ng136_1.4_c013",
      "document_name": "Hypertension in adults: diagnosis and management",
      "organization": "NICE",
      "section_number": "1.4",
      "section_title": "Starting antihypertensive drug treatment",
      "page_numbers": [
        18,
        19
      ],
      "recommendation_ids": [
        "1.4.15",
        "1.4.16"
      ]
    }
  ],
  "confidence": {
    "level": "high",
    "reason": "100% verified claim support against primary guideline recommendation evidence."
  },
  "limitation": null,
  "latency_ms": 1142.5,
  "retrieval_confidence": {
    "level": "high",
    "score": 0.88,
    "top_score": 0.88,
    "score_gap": 0.12,
    "recommendation_chunk_count": 2,
    "document_diversity": ["nice_ng136"],
    "sufficient_evidence": true,
    "reason": "High cross-encoder match score with primary recommendation chunk."
  }
}
```

---

### 3.4 Out-of-Scope Safe Refusal Example (`POST /api/v1/query`)

**Request Body**:
```json
{
  "query": "What antibiotic should be prescribed for bacterial pneumonia in adults?"
}
```

**Response (`200 OK`)**:
```json
{
  "request_id": "b1e9c2a3-8812-40f4-b258-299e1c120011",
  "status": "out_of_scope",
  "answer": "This decision support service is strictly scoped to adult primary hypertension clinical guidelines (NICE NG136 and WHO 2021). The requested medical topic ('bacterial pneumonia') falls outside the guideline corpus scope.",
  "claims": [],
  "citations": [],
  "confidence": {
    "level": "low",
    "reason": "Input query classified as out-of-scope; safe refusal enforced."
  },
  "limitation": "This system provides guidance only for adult hypertension diagnosis, risk assessment, blood pressure targets, and pharmacological management.",
  "latency_ms": 18.2,
  "retrieval_confidence": null
}
```

---

### 3.5 Traceable Evidence Chunk Lookup (`GET /api/v1/evidence/{chunk_id}`)
Retrieves official full text and metadata for a chunk from the frozen ingested corpus.

**Request**:
```http
GET /api/v1/evidence/nice_ng136_1.4_c013 HTTP/1.1
Host: localhost:8000
```

**Response (`200 OK`)**:
```json
{
  "rank": 1,
  "score": 1.0,
  "chunk_id": "nice_ng136_1.4_c013",
  "document_id": "nice_ng136",
  "document_name": "Hypertension in adults: diagnosis and management",
  "organization": "NICE",
  "source_url": "https://www.nice.org.uk/guidance/ng136",
  "section_number": "1.4",
  "section_title": "Starting antihypertensive drug treatment",
  "page_number": 18,
  "page_numbers": [18, 19],
  "recommendation_ids": ["1.4.15", "1.4.16"],
  "content_type": "recommendation",
  "text": "1.4.15 Offer an ACE inhibitor or an ARB to people aged under 55 who are not of Black African or African-Caribbean family origin..."
}
```

**Error Response (`404 Not Found`)**:
```json
{
  "error": {
    "code": "CHUNK_NOT_FOUND",
    "message": "Evidence chunk with ID 'nice_ng136_unknown_999' was not found in the official corpus.",
    "request_id": "8a7b6c5d-4e3f-2a1b-0c9d-8e7f6a5b4c3d"
  }
}
```

---

## 4. Standardized Error Response Envelope

All API errors return a uniform JSON error envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description of error.",
    "request_id": "correlation-uuid"
  }
}
```

### Registered Error Codes
| Code | HTTP Status | Description |
|---|---|---|
| `INVALID_QUERY` | 400 / 422 | Query is empty, contains only whitespace, or exceeds maximum length (1000 chars). |
| `CHUNK_NOT_FOUND` | 404 | Requested chunk ID does not exist in the official guideline corpus. |
| `SERVICE_NOT_READY` | 503 | Backend models or data artifacts are still initializing. |
| `INTERNAL_ERROR` | 500 | Unexpected server error (sanitized to prevent secret or trace leakage). |
