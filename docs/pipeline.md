# Pipeline Operations & Execution Manual

**Project:** `medical-evidence-rag`  
**Purpose:** Standard Operating Procedure (SOP) for data ingestion, chunking, indexing, evaluation, and retrieval execution.

---

## 1. Environment & Setup

### Prerequisites
- Python 3.10 or higher
- Git
- PyTorch with CPU/CUDA support

### Setup Steps
```bash
# Clone repository
git clone https://github.com/your-org/medical-evidence-rag.git
cd medical-evidence-rag

# Setup virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install exact dependencies
pip install -r requirements.txt
```

---

## 2. Pipeline Execution Stages

The entire pipeline can be operated through the unified CLI entrypoint: `python -m scripts.pipeline <command>`.

### Stage 0: Status Check
Verify that all source PDFs, configuration files, processed artifacts, and evaluation datasets exist and are valid.
```bash
python -m scripts.pipeline status
```

### Stage 1: Document Ingestion (PDF -> Pages & Sections)
Extracts and cleans physical pages from `data/raw/nice_ng136.pdf` (52 pages) and `data/raw/who_hypertension.pdf` (61 pages), performs line-level header/footer cleaning, applies page eligibility masks from `configs/page_scope.yaml`, and segments into logical section blocks.
```bash
python -m scripts.pipeline ingest
# Or directly:
python -m scripts.build.build_pages
python -m scripts.build.build_sections
```
- **Outputs Produced:**
  - `data/processed/pages.jsonl` (113 pages)
  - `data/processed/page_inventory.csv` (Character stats & line bounds)
  - `data/processed/section_segments.jsonl` (66 logical sections)

### Stage 2: Section-Aware Chunking (Sections -> Chunks)
Applies the frozen chunk configuration `K_400_700_800_75` (`min_tokens=400`, `target_tokens=700`, `max_tokens=800`, `overlap_tokens=75`) to construct 35 official chunks with clinical metadata and recommendation IDs.
```bash
python -m scripts.pipeline build-chunks
# Or directly:
python -m scripts.build.build_chunks
```
- **Outputs Produced:**
  - `data/processed/chunks.jsonl` (35 official chunks)

### Stage 3: Embedding Matrix Generation (Chunks -> Vectors)
Encodes the 35 chunks using `BAAI/bge-m3` into unit-normalized 1024-dimensional float32 vectors and saves to compressed `.npz` format.
```bash
python -m scripts.pipeline build-embeddings
# Or directly:
python -m scripts.build.build_embeddings
```
- **Outputs Produced:**
  - `data/processed/final_embeddings.npz` (35, 1024 float32 matrix)
  - `data/processed/final_embedding_metadata.json`

### Stage 4: Production Artifact Validation
Runs all structural, metadata, and embedding matrix validation suites to guarantee 100% data integrity before deployment or Day 3 generation.
```bash
python -m scripts.pipeline validate
# Or directly:
python -m scripts.validate.validate_all
```

### Stage 5: Retrieval Benchmark Evaluation
Evaluates the complete 6-strategy retrieval benchmark across the 40 clinical evaluation queries (36 in-scope, 4 out-of-scope).
```bash
python -m scripts.pipeline evaluate
# Or directly:
python -m scripts.evaluate.evaluate_day2
```

### Stage 6: Interactive Evidence Retrieval
Executes the frozen retrieval pipeline (Dense + BM25 V2 -> RRF @20 -> Metadata-Aware Cross-Encoder -> Top-5 Evidence) for any clinical query in English or Arabic:
```bash
python -m scripts.pipeline retrieve --query "What is the recommended blood pressure target for adults under 65?" --top-k 5
```

---

## 3. Rebuilding the Complete Pipeline from Scratch

To rebuild all artifacts end-to-end from raw PDFs to validated embeddings:
```bash
python -m scripts.pipeline all
```
Expected output:
1. Extraction of 113 pages into `data/processed/pages.jsonl`.
2. Detection of 66 section segments into `data/processed/section_segments.jsonl`.
3. Generation of 35 section-aware chunks into `data/processed/chunks.jsonl`.
4. Encoding of `(35, 1024)` vectors into `data/processed/final_embeddings.npz`.
5. 100% pass on all chunk, metadata, and embedding validation suites.

---

## 4. Automated Testing

Run the full pytest suite:
```bash
python -m pytest -v
```
All 21 unit and integration tests should pass in under 45 seconds.
