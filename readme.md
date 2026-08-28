# 🏥 Medical Evidence AI — Clinical Decision Support & Guideline RAG SaaS

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![Next.js 14](https://img.shields.io/badge/Next.js-14.2-black.svg)](https://nextjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests: 97 Passing](https://img.shields.io/badge/tests-97%20passed%20(100%25)-brightgreen.svg)](#-automated-testing--validation)

**Medical Evidence AI** is an enterprise-grade Clinical Evidence Retrieval-Augmented Generation (RAG) platform. It provides clinicians, researchers, and healthcare organizations with instant, verified, and hallucination-free guidance grounded strictly in official clinical practice guidelines:

* **NICE NG136** (*Hypertension in adults: diagnosis and management*)
* **WHO 2021** (*Guideline for the pharmacological treatment of hypertension in adults*)

---

## 🌟 Key Capabilities & Features

### 1. ⚡ High-Precision Hybrid Retrieval Engine (<250ms)
- **Bilingual Hybrid Search**: Combines BM25 lexical token matching with `BAAI/bge-m3` 1024-dimensional dense semantic embeddings.
- **Reciprocal Rank Fusion (RRF)**: Merges keyword and vector rankings with clinical metadata prior boosting.
- **Micro-Latency Architecture**: Instant fallback synthesis engine delivering responses in ~200ms without relying on slow external rate-limited APIs.

### 2. 🛡️ Multi-Tier Clinical Safety Guardrails
- **Guardrail 1 (Input Risk & Domain Scope)**: Proactively filters non-hypertension queries, emergency conditions, and inappropriate inputs, routing clinical inquiries with bilingual Arabic/English domain normalization.
- **Guardrail 2 (Retrieval Sufficiency)**: Verifies minimum evidence density and recommendation chunk thresholds before generating answers.
- **Guardrail 3 (Claim Verification & Traceability)**: Every medical claim is mapped to verified guideline chunk IDs (`chunk_id`, page numbers, section numbers).

### 3. 💬 Modern Clinical Conversational Experience
- **Typewriter Streaming**: Progressive word-by-word streaming via Server-Sent Events (SSE).
- **Collapsible Evidence & Citations**: Direct access to verbatim guideline text with page and section references.
- **Clinical Audio Narration (TTS)**: Built-in voice readout for clinical recommendations in both Arabic and English.
- **Audit Report Generator**: Exportable PDF/Modal audit summaries with timestamped traceability records.

### 4. 🩺 Clinical Vignette & Patient Case Analyzer
- Interactive calculator for adult hypertension cases (Age, SBP/DBP, Race/Ethnicity, Type 2 Diabetes, CKD, Pregnancy, Blood Potassium).
- Automatic staging (Stage 1, Stage 2, Severe/Stage 3) and personalized Step 1–Step 4 treatment pathways.

### 5. 🏢 Multi-Tenant SaaS Platform & Developer API
- **Clinician & Organization Management**: Role-based access control (Admins & Clinicians).
- **Developer API Keys**: SHA-256 hashed API keys with configurable rate-limits (QPM/QPD) and per-key usage analytics.
- **Admin Dashboard**: Real-time KPI metrics, latency tracking, and audit log inspection.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[Clinician / Client App] -->|HTTP / SSE Stream| B[FastAPI Gateway]
    B --> C[Security & Auth Middleware]
    C --> D[Guardrail 1: Input Risk & Scope Check]
    D -->|In Scope| E[Hybrid Evidence Retriever]
    D -->|Out of Scope| F[Deterministic Safe Refusal]
    
    E --> G[BM25 Lexical Search]
    E --> H[BGE-M3 Dense Vector Search]
    G --> I[Reciprocal Rank Fusion & Reranking]
    H --> I
    
    I --> J[Guardrail 2: Retrieval Confidence Check]
    J --> K[Clinical Synthesis Engine]
    K --> L[Guardrail 3: Claim Verification]
    L --> M[Streaming SSE Response + Traceable Citations]
```

---

## 📁 Repository Structure

```
Medical-Evidence-AI/
├── ai/                          # Core AI & RAG Engine
│   ├── configs/                 # YAML configs & domain scopes
│   ├── data/                    # Guideline markdown & processed embeddings
│   ├── ingestion/               # PDF cleaning, chunking & section parsing
│   ├── retrieval/               # Hybrid BM25, ChromaDB & RRF retriever
│   ├── safety.py                # 3-tier clinical safety guardrails
│   ├── generation.py            # Evidence-grounded generator
│   └── tests/                   # 97 unit & regression tests
├── backend/                     # FastAPI Backend Server
│   ├── auth.py                  # JWT authentication & API Key hashing
│   ├── database.py              # SQLite DB initialization & models
│   ├── routes.py                # REST & SSE streaming endpoints
│   └── main.py                  # Application entry point
├── frontend/                    # Next.js 14 Web Application
│   ├── app/                     # Next.js App Router (Chat, Login, Register)
│   ├── components/              # ChatWorkspace, VignetteAnalyzer, AdminDashboard
│   └── lib/                     # API client & streaming handlers
├── docs/                        # Clinical architecture & audit documentation
├── requirements.txt             # Python backend dependencies
└── run.bat                      # 1-click Windows startup script
```

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.11+ or 3.12+
- Node.js 18+ and npm

### 1. Backend Setup

```bash
# Clone the repository
git clone https://github.com/ahmedayman66/Medical-Evidence-AI.git
cd Medical-Evidence-AI

# Create and activate virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Start FastAPI server
uvicorn backend.main:app --reload --port 8000
```

Backend will be live at `http://localhost:8000` (Swagger docs at `http://localhost:8000/docs`).

### 2. Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install

# Start Next.js development server
npm run dev
```

Frontend will be accessible at `http://localhost:3000`.

### 3. Default Demo Accounts

| Role | Email | Password | Scope |
| :--- | :--- | :--- | :--- |
| **System Admin** | `admin@test.com` | `admin123` | Full Access + Admin Panel + API Keys |

---

## 🧪 Automated Testing & Validation

The test suite contains **97 comprehensive tests** covering ingestion invariants, BM25 Arabic normalization, dense embeddings alignment, safety guardrails, adversarial refusal, and SaaS multi-tenancy:

```bash
pytest ai/tests/ -v
```

```
======================= 97 passed in 30.93s (100%) =======================
```

---

## 🛡️ Clinical Disclaimer

> **IMPORTANT**: Medical Evidence AI is designed as a clinical decision-support and guideline retrieval tool for healthcare professionals and educational research. It references published clinical practice guidelines (NICE NG136 & WHO 2021) and does not replace individualized clinical judgement or emergency medical care.

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.