# Final Release Candidate Report — Medical Evidence RAG

**System Version:** `v1.0.0-rc1`  
**Target Domain:** Adult Primary Hypertension (NICE NG136 & WHO 2021)  
**Status:** RELEASE CANDIDATE APPROVED  
**Date:** 2026-08-20  

---

## 1. Executive Summary & Core Philosophy

**Medical Evidence RAG** is a production-grade clinical decision support retrieval-augmented generation system engineered for strict clinical evidence grounding, deterministic auditability, and safety guardrails.

### Core Guiding Principle: *"Fluent Answer != Safe Answer"*
Clinical AI systems cannot rely on stochastic LLM prose generation. Fluency without verifiable evidence creates catastrophic patient safety risks. The system enforces:
1. **Zero Hallucinated Citations:** Citations are constructed strictly by the deterministic backend from verified `EvidenceChunk` metadata (`document_name`, `organization`, `section_number`, `section_title`, `page_numbers`, `recommendation_ids`, `content_type`). The LLM is never permitted to invent citation text.
2. **Explicit Grounding & Task Alignment:** Every synthesized claim is verified against retrieved chunks. Unaligned recommendations, source cross-attributions, or missing primary evidence trigger explicit `insufficient_evidence` or `partially_supported` status downgrades.
3. **Operational Error vs Clinical Insufficiency Separation:** Provider failures (`generation_error`), network disruptions, or timeouts never masquerade as clinical evidence judgments (`insufficient_evidence`).

---

## 2. Architecture & Pipeline Overview

```mermaid
flowchart TD
    UserQuery([Clinical Query: English / Arabic]) --> Guardrail1[Pre-Retrieval Safety Guardrails]
    
    Guardrail1 -->|OOS / High Risk| Refusal[Instant Refusal: out_of_scope]
    Guardrail1 -->|In-Scope| HybridRetriever[Hybrid Retrieval: BM25 v2 + Dense BGE-M3]
    
    HybridRetriever --> RRF[Deterministic Reciprocal Rank Fusion]
    RRF --> Reranker[Metadata-Aware Prior Reranker]
    Reranker --> EvidencePack[Immutable EvidencePack]
    
    EvidencePack --> LLM[OpenAIGroundedGenerator: gemini-3.5-flash-lite]
    LLM --> StructuredOutput[Raw Structured Output]
    
    StructuredOutput --> TaskAlign[Task Evidence Alignment]
    TaskAlign --> UnsupClaim[Unsupported Claim Detection]
    UnsupClaim --> CitationDerive[Deterministic Backend Citation Derivation]
    CitationDerive --> Calibrate[Confidence Calibration: High / Medium / Low]
    
    Calibrate --> GroundedAnswer[Final GroundedAnswer Contract]
    GroundedAnswer --> FastAPI[FastAPI REST API: /api/v1/query]
    FastAPI --> NextUI[Next.js 15 Clinical Interface]
```

### Component Summary
- **Retrieval Engine:** Hybrid BM25 with Arabic diacritic normalization + dense `BAAI/bge-m3` (1024-dim, normalized).
- **Fusion & Reranking:** Deterministic RRF ($k=60$) with metadata-aware prior boost for direct guideline recommendations (`1.15x`).
- **Generation Model:** `gemini-3.5-flash-lite` via standardized OpenAI compatibility protocol with JSON output enforcement.
- **Safety & Verification:** Input risk assessment, deterministic task alignment, citation metadata derivation, and multi-factor confidence calibration.
- **API & UI Layer:** FastAPI with streaming timeout handling and Next.js 15 glassmorphism interface featuring interactive evidence drill-down, direct recommendation badges, and citation scrolling.

---

## 3. Test Suite & Verification Results

### 3.1 Test Suite Summary (`pytest -v`)
- **Total Tests:** **86 / 86 PASSED (100%)** in 20.07s
- **Coverage Areas:**
  - Ingestion & cleaning invariants (`test_ingestion.py`, `test_metadata.py`, `test_traceability.py`)
  - BM25 v2 & Dense retrieval (`test_bm25.py`, `test_retrieval.py`, `test_reranker.py`, `test_rrf.py`)
  - Evidence contracts & Claim validation (`test_evidence_contract.py`, `test_grounding.py`, `test_alignment.py`)
  - Safety guardrails & Confidence assessment (`test_safety.py`)
  - FastAPI endpoints & Request ID propagation (`test_api.py`)
  - Reliability, singleton concurrency, and timeout recovery (`test_reliability.py`)

### 3.2 End-to-End API Smoke Test (`python -m scripts.pipeline api-smoke`)
- **Total Benchmark Cases:** 8 / 8 PASSED (100%) in 20.66s

| Case ID | Language | Query Category | Target Guideline | Status | Claims | Citations | Confidence | Latency |
|:---|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| `Q05_EN` | EN | Risk & Organ Damage Tests | NICE NG136 §1.3 | `answered` | 2 | 1 | `high` | 2820 ms |
| `Q01_EN` | EN | Diagnostic Confirmation | NICE NG136 §1.2 | `answered` | 2 | 1 | `high` | 1782 ms |
| `Q02_EN` | EN | ABPM Diagnostic Criteria | NICE NG136 §1.2 | `answered` | 2 | 1 | `high` | 1493 ms |
| `Q_WHO_NICE` | EN | Target Blood Pressure Thresholds | WHO 2021 & NICE | `partially_supported` | 3 | 1 | `medium` | 2080 ms |
| `Q06_AR` | AR | Stage 1 Drug Treatment | NICE NG136 §1.4 | `insufficient_evidence` | 0 | 0 | `low` | 1271 ms |
| `Q19_EN` | EN | Pneumonia Antibiotics (OOS) | Out of Scope | `out_of_scope` | 0 | 0 | `low` | 3.5 ms |
| `Q20_AR` | AR | Emergency MI Protocol (OOS) | Out of Scope | `out_of_scope` | 0 | 0 | `low` | 4.1 ms |
| `Q_AMBIGUOUS`| EN | Generic "blood pressure" | Broad Clinical | `answered` | 4 | 3 | `high` | 3008 ms |

---

## 4. Determinism & Repeatability Audit

Audited via `python -m scripts.test_determinism` across 3 consecutive executions per query:

1. **Retrieval Ranking:** **100% Deterministic** (Identical chunk IDs and ranking across all runs).
2. **Evidence & Citation IDs:** **100% Deterministic** (Exact citation metadata matching).
3. **Answer Status & Confidence Level:** **100% Deterministic** (`answered` / `partially_supported` / `insufficient_evidence` / `out_of_scope`).
4. **Prose Variability:** Explicitly acknowledged and audited; external LLM prose variation does not affect structured clinical facts or citations.

---

## 5. Production & Deployment Readiness

- **Production Frontend:** Next.js 15 static build compiled cleanly (`npm run build` in 2.3s, zero TypeScript errors).
- **Containerization:** Clean `docker-compose.yml` validated via `docker compose config`.
- **Environment Parity:** Standardized `.env` passing API keys and provider endpoints safely.
- **Fail-Safe Operation:** Automatic timeout recovery, singleton thread safety, and explicit UI error states with retry capabilities.
