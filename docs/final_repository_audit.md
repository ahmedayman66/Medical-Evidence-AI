# Final Repository Audit & Classification

**Date**: August 20, 2026  
**Status**: Authoritative Final Audit  

This document inventories every directory and file in the `medical-evidence-rag` repository, classifying them according to runtime, testing, build, evaluation, documentation, historical, duplicate, dead, or local-only roles.

---

## Classification Schema

- **ACTIVE_RUNTIME**: Essential code, data, or config required for backend/frontend execution at runtime.
- **BUILD**: Containerization, package manifests, or build-tool configurations.
- **TEST**: Test suites and test fixtures for CI/validation.
- **EVALUATION**: Golden evaluation datasets or evaluation reporting scripts.
- **DOCUMENTATION**: Authoritative user, API, deployment, or architecture documentation.
- **HISTORICAL**: Past experiment reports, historical optimization runs, or archived code.
- **DUPLICATE**: Files redundant with another authoritative file.
- **DEAD**: Obsolete files safe to remove.
- **LOCAL_ONLY**: Development caches, virtualenvs, local environment overrides, or build outputs that MUST NOT be committed to git or included in release archives.

---

## Complete Repository Inventory

### 1. Root Files & Build Infrastructure

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `README.md` | Authoritative system documentation & launch guide | DOCUMENTATION | Project Root, GitHub | No | No | Yes |
| `requirements.txt` | Python backend dependencies | BUILD | Dockerfile.backend, Setup | No | No | Yes |
| `package.json` | Root workspace file | BUILD | Workspace | No | No | Yes |
| `package-lock.json` | Root npm lockfile | BUILD | npm | No | No | Yes |
| `.env.example` | Template for environment configuration | DOCUMENTATION | Deployment Docs | No | No | Yes |
| `.env` | Local environment variables and API keys | LOCAL_ONLY | Runtime settings | No | No | No |
| `.gitignore` | Version control exclusion rules | BUILD | Git | No | No | Yes |
| `Dockerfile.backend` | Docker build specification for FastAPI backend | BUILD | docker-compose.yml | No | No | Yes |
| `Dockerfile.frontend` | Docker build specification for Next.js frontend | BUILD | docker-compose.yml | No | No | Yes |
| `docker-compose.yml` | Multi-container composition specification | BUILD | Deployment Docs | No | No | Yes |
| `conftest.py` | Pytest fixtures and environment setup | TEST | pytest | No | No | Yes |

---

### 2. Backend Application (`api/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `api/__init__.py` | Package initialization | ACTIVE_RUNTIME | `api` module | No | No | Yes |
| `api/main.py` | FastAPI app entry point, lifespan, CORS, middleware | ACTIVE_RUNTIME | `uvicorn`, Docker | No | No | Yes |
| `api/routes.py` | REST endpoints (`/query`, `/health`, `/ready`) | ACTIVE_RUNTIME | `api/main.py` | No | No | Yes |
| `api/schemas.py` | Pydantic Request/Response models & schemas | ACTIVE_RUNTIME | `api/routes.py` | No | No | Yes |
| `api/dependencies.py` | Pipeline & Retriever singleton dependencies | ACTIVE_RUNTIME | `api/routes.py` | No | No | Yes |
| `api/errors.py` | Standardized error contracts and HTTP exceptions | ACTIVE_RUNTIME | `api/routes.py` | No | No | Yes |

---

### 3. Core Engine (`src/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `src/__init__.py` | Package marker | ACTIVE_RUNTIME | Python import | No | No | Yes |
| `src/alignment.py` | Task-evidence alignment verification | ACTIVE_RUNTIME | `src/generation.py` | No | No | Yes |
| `src/embeddings.py` | Local embedding generation & caching (FastEmbed) | ACTIVE_RUNTIME | `src/retrieval/` | No | No | Yes |
| `src/evaluation.py` | RAG evaluation metrics calculation | EVALUATION | `scripts/evaluate.py` | No | No | Yes |
| `src/evidence.py` | Evidence pack models and verification | ACTIVE_RUNTIME | `src/generation.py` | No | No | Yes |
| `src/generation.py` | Grounded LLM generation & citation derivation | ACTIVE_RUNTIME | `api/dependencies.py` | No | No | Yes |
| `src/grounding.py` | Structural grounding & NLI verification | ACTIVE_RUNTIME | `src/generation.py` | No | No | Yes |
| `src/safety.py` | Clinical input risk, out-of-scope & safety rules | ACTIVE_RUNTIME | `api/dependencies.py` | No | No | Yes |
| `src/utils.py` | Helper utilities, logging, text formatting | ACTIVE_RUNTIME | `src/` modules | No | No | Yes |
| `src/config/settings.py` | Authoritative settings loader via PyYAML & Pydantic | ACTIVE_RUNTIME | `src/` modules | No | No | Yes |
| `src/ingestion/` | PDF cleaning, section detection & chunking | ACTIVE_RUNTIME | `scripts/pipeline.py` | No | No | Yes |
| `src/retrieval/` | BM25, Hybrid, RRF & Reranker retrieval services | ACTIVE_RUNTIME | `src/generation.py` | No | No | Yes |

---

### 4. Configuration (`configs/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `configs/default.yaml` | Authoritative runtime configuration | ACTIVE_RUNTIME | `src/config/settings.py` | No | No | Yes |
| `configs/page_scope.yaml` | Historic page-scoped indexing configuration | HISTORICAL | Stale scripts | Yes (Archive) | Yes | No |
| `configs/scope.yaml` | Scope rules configuration (merged into default.yaml) | HISTORICAL | Stale scripts | Yes (Archive) | Yes | No |

---

### 5. Data Assets (`data/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `data/raw/nice_ng136.pdf` | Raw NICE NG136 Guideline PDF | ACTIVE_RUNTIME | Ingestion pipeline | No | No | Yes |
| `data/raw/who_hypertension.pdf` | Raw WHO 2021 Guideline PDF | ACTIVE_RUNTIME | Ingestion pipeline | No | No | Yes |
| `data/processed/chunks.jsonl` | Production chunk index | ACTIVE_RUNTIME | BM25 & Retrieval | No | No | Yes |
| `data/processed/final_embeddings.npz` | Pre-computed dense embeddings matrix | ACTIVE_RUNTIME | Retrieval Service | No | No | Yes |
| `data/processed/final_embedding_metadata.json` | Index metadata for embeddings | ACTIVE_RUNTIME | Retrieval Service | No | No | Yes |
| `data/processed/pages.jsonl` | Processed raw pages | HISTORICAL | Ingestion output | No | Yes | Yes |
| `data/processed/section_segments.jsonl` | Section-level segments | HISTORICAL | Ingestion output | No | Yes | Yes |
| `data/processed/page_inventory.csv` | Guideline page mapping inventory | HISTORICAL | Ingestion audit | No | Yes | Yes |
| `data/processed/reports/*` | Historical benchmarks and diagnostics | HISTORICAL | Documentation audit | No | Yes | Yes |
| `data/processed/archive/*` | Historical chunk optimization runs | ARCHIVE | Diagnostic history | No | Yes | No |

---

### 6. Evaluation Datasets (`eval/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `eval/retrieval_eval.json` | Standard retrieval evaluation benchmark dataset | EVALUATION | `scripts/evaluate.py` | No | No | Yes |
| `eval/day4_safety_eval.json` | Safety and out-of-scope test evaluation matrix | EVALUATION | `scripts/evaluate.py` | No | No | Yes |

---

### 7. Scripts (`scripts/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `scripts/pipeline.py` | Unified CLI controller for index/eval/api | ACTIVE_RUNTIME | CLI / Makefile | No | No | Yes |
| `scripts/validate.py` | Guideline dataset and artifact validator | TEST | CLI | No | No | Yes |
| `scripts/smoke_api.py` | Full REST API end-to-end smoke test suite | TEST | Release Gate | No | No | Yes |
| `scripts/test_determinism.py` | System-wide determinism verification script | TEST | Release Gate | No | No | Yes |
| `scripts/evaluate.py` | Authoritative combined retrieval & safety evaluator | EVALUATION | Release Gate | No | No | Yes |
| `scripts/evaluate_day4.py` | Historic Day 4 specific safety evaluator | HISTORICAL | Superseded by evaluate.py | Yes (Archive) | Yes | No |
| `scripts/evaluate_generation.py` | Historic generation evaluator | HISTORICAL | Superseded by evaluate.py | Yes (Archive) | Yes | No |
| `scripts/generate.py` | Single query runner utility | HISTORICAL | Developer CLI | No | Yes | Yes |
| `scripts/archive/*` | Historical BM25/reranker diagnostic scripts | HISTORICAL | Internal dev | No | Yes | No |

---

### 8. Frontend Application (`frontend/`)

| File Path | Purpose | Classification | Referenced By | Safe to Delete? | Safe to Archive? | Final Submission? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `frontend/package.json` | Frontend package dependencies | BUILD | npm, Docker | No | No | Yes |
| `frontend/app/` | Next.js App Router pages and layout | ACTIVE_RUNTIME | Next.js Server | No | No | Yes |
| `frontend/components/` | UI components (EvidencePanel, StatusBadge, etc.) | ACTIVE_RUNTIME | `frontend/app/` | No | No | Yes |
| `frontend/lib/` | API client and type definitions | ACTIVE_RUNTIME | Components | No | No | Yes |

---

### 9. Development / Runtime Caches (Must exclude from git/submission)

| File Path / Pattern | Purpose | Classification | Exclusion Action |
| :--- | :--- | :--- | :--- |
| `.venv/` | Local Python Virtual Environment | LOCAL_ONLY | In `.gitignore` |
| `__pycache__/` | Compiled Python bytecode | LOCAL_ONLY | In `.gitignore` |
| `.pytest_cache/` | Pytest internal run cache | LOCAL_ONLY | In `.gitignore` |
| `frontend/.next/` | Next.js build cache and bundle output | LOCAL_ONLY | In `.gitignore` |
| `frontend/node_modules/` | Frontend npm dependencies | LOCAL_ONLY | In `.gitignore` |
| `node_modules/` | Root npm dependencies | LOCAL_ONLY | In `.gitignore` |
