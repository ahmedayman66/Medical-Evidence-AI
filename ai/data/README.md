# Data Directory Guide

This directory contains the clinical guideline source documents, intermediate processed artifacts, official frozen retrieval representations, and benchmark reports.

---

## Directory Structure

```
data/
├── raw/                                 # Official clinical source PDFs (immutable)
│   ├── nice_ng136.pdf                   # NICE NG136 (Hypertension in adults: diagnosis & management)
│   └── who_hypertension.pdf             # WHO Guideline for pharmacological treatment of hypertension
│
├── processed/                           # Pipeline processing artifacts & official frozen models
│   ├── pages.jsonl                      # Extracted and cleaned PDF pages
│   ├── page_inventory.csv               # Page-level character and line statistics
│   ├── section_segments.jsonl           # 66 segmented logical section blocks
│   ├── chunks.jsonl                     # [FROZEN] 35 official section-aware chunks (Config K)
│   ├── final_embeddings.npz             # [FROZEN] BAAI/bge-m3 (35, 1024) normalized embedding matrix
│   ├── final_embedding_metadata.json    # [FROZEN] Embedding metadata and configuration
│   │
│   ├── reports/                         # Benchmark and evaluation reports
│   │   ├── day2_retrieval_final_report.json   # Full Day 2 retrieval freeze report
│   │   ├── day2_final_evaluation.json         # Full 6-strategy comparative metrics
│   │   ├── bm25_v1_diagnostic.json            # Forensic diagnostic report for BM25 V1
│   │   ├── bm25_v2_comparison.json            # BM25 V1 vs V2 benchmark comparison
│   │   ├── reranker_report.json               # Cross-encoder reranker benchmark
│   │   ├── embedding_benchmark.json           # Embedding model comparison benchmark
│   │   └── chunk_optimization_report_v2.json  # Chunk configuration search report (K winner)
│   │
│   └── archive/                         # Archived historical experiment data
│       ├── chunk_optimization/          # Day 1 exploratory chunk configurations
│       └── chunk_optimization_v2/       # Day 2 exploratory chunk configurations (A-K)
```

---

## Official Frozen Day 2 Artifacts

| Artifact | File Path | Format | Description |
| :--- | :--- | :--- | :--- |
| **Chunks** | `data/processed/chunks.jsonl` | JSONL | 35 section-aware chunks (K: 400-700-800-75) |
| **Embeddings** | `data/processed/final_embeddings.npz` | Compressed NPZ | Normalized float32 matrix `(35, 1024)` |
| **Metadata** | `data/processed/final_embedding_metadata.json` | JSON | Model ID (`BAAI/bge-m3`), dimension, similarity |

---

## Evidence Traceability Contract

Every chunk in `chunks.jsonl` satisfies the strict clinical evidence contract:
- `chunk_id`: Unique identifier (e.g. `nice_ng136_1.4_c014`, `who_hypertension_3.1_c005`)
- `document_id`: Source identifier (`nice_ng136` or `who_hypertension`)
- `document_name`: Full official title
- `organization`: Publishing body (`NICE` or `WHO`)
- `source_url`: Official URL for source verification
- `section_number`: Clinical section number (e.g. `1.4`, `3.1`, or `None` for special context)
- `section_title`: Section heading title
- `page_number`: Primary citation page number in physical PDF
- `page_numbers`: Contributing page numbers
- `recommendation_ids`: List of specific recommendation numbers contained in chunk
- `content_type`: Classification (`"recommendation"` or `"supporting"`)
- `text`: Cleaned clinical text
