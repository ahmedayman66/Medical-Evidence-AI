# System Architecture & Technical Specification

**Project:** `medical-evidence-rag`  
**Domain:** Adult Primary Hypertension  
**Clinical Sources:** NICE NG136 & WHO Hypertension Guideline  
**Version:** 1.0.0 (Pre-Day 3 Production Readiness)

---

## 1. Architectural Philosophy

Medical guideline RAG requires an uncompromising standard of accuracy, strict evidence boundaries, and full provenance traceability. Unlike open-domain question answering, hallucinations or out-of-context clinical recommendations carry high real-world risk.

The architecture of `medical-evidence-rag` is built on four core principles:
1. **Section-Aware Atomic Chunking:** Recommendations must never be fragmented across arbitrary token boundaries; preamble and supporting text must retain section context.
2. **Hybrid Multi-Stage Retrieval:** Dense semantic embeddings (BGE-M3) capture high-level clinical intent across languages (English and Arabic), while BM25 V2 captures precise clinical terminology and section headings.
3. **Reciprocal Rank Fusion (RRF):** Robust rank-based fusion avoids score-scale calibration issues between cosine similarity and BM25 scores.
4. **Metadata-Aware Cross-Encoder Reranking:** High-capacity cross-attention evaluates query-passage relevance, combined with a clinically motivated prior boost for explicit recommendation evidence.

---

## 2. End-to-End Data Flow

```mermaid
flowchart TD
    subgraph Offline Ingestion & Indexing Pipeline
        P1[nice_ng136.pdf\n52 pages] -->|pypdf & clean.py| PG[pages.jsonl\n113 physical pages]
        P2[who_hypertension.pdf\n61 pages] -->|pypdf & clean.py| PG
        
        PG -->|page_scope.yaml filtering\n& section_detection.py| SS[section_segments.jsonl\n66 section segments]
        
        SS -->|chunker.py\nK: 400-700-800-75| CK[chunks.jsonl\n35 official chunks]
        
        CK -->|BGE-M3 model\nUnit L2 Normalized| EMB[final_embeddings.npz\n35 x 1024 float32 matrix]
    end

    subgraph Online Query Retrieval Service
        Q[Clinical Query\nEN / AR] --> DR[Dense Search\nCosine @10]
        Q --> BR[BM25 V2 Search\nk1=1.5, b=0.75\ntitle_weight=0.5 @10]
        
        EMB --> DR
        CK --> BR
        
        DR -->|Rank 1..10| RRF[Reciprocal Rank Fusion\nk=60, Candidate Pool=20]
        BR -->|Rank 1..10| RRF
        
        RRF -->|Top-20 Chunks| CE[Cross-Encoder Reranker\nBAAI/bge-reranker-v2-m3]
        Q --> CE
        
        CE -->|Raw Neural Logits| MA[Metadata-Aware Prior\n+0.08 Boost if content_type == 'recommendation']
        
        MA --> EV[Top-5 Evidence Chunks\nwith Complete Traceability Metadata]
    end
```

---

## 3. Component Details & Mathematical Formulations

### A. Section-Aware Chunking (Configuration K)
- **Parameters:** `min_tokens=400`, `target_tokens=700`, `max_tokens=800`, `overlap_tokens=75`.
- **Invariants:**
  - Chunks never cross major guideline section boundaries.
  - Individual recommendations are preserved as atomic units whenever token length $\le 800$.
  - When packing multiple small recommendation units, a sliding overlap of 75 tokens is maintained across chunk boundaries to preserve transitional context.
  - Total corpus yield: **35 chunks** (19 NICE NG136, 16 WHO Hypertension).

### B. Dense Semantic Retrieval
- **Model:** `BAAI/bge-m3` (1024-dimensional bilingual dense representation).
- **Metric:** Cosine similarity via inner product on $L_2$-normalized vectors:
$$\text{Score}_{\text{dense}}(q, c) = \frac{\mathbf{e}_q \cdot \mathbf{e}_c}{\|\mathbf{e}_q\| \|\mathbf{e}_c\|} = \mathbf{e}_q \cdot \mathbf{e}_c \quad (\text{since } \|\mathbf{e}\|=1)$$
- **Candidate Depth:** Top-10 chunks.

### C. Lexical Retrieval (BM25 V2)
- **Parameters:** $k_1 = 1.5$, $b = 0.75$, `title_weight = 0.5`.
- **Stopwords:** Conservative medical-safe English stopword list (removes generic syntax words like `"what"`, `"is"`, `"the"`, but retains clinical negation and relation terms).
- **Arabic Normalization:** Conservative normalization (Unicode NFKC, diacritics removal, Alef variants $\to$ `ا`, Alef Maqsura $\to$ `ي`, **preserving Taa Marbuta `ة`** to avoid semantic collisions in Arabic clinical terms).
- **Field Scoring:**
$$\text{Score}_{\text{BM25}}(q, c) = \sum_{t \in q \cap c} \text{IDF}(t) \cdot \frac{\text{TF}(t, c) \cdot (k_1 + 1)}{\text{TF}(t, c) + k_1 \cdot \left(1 - b + b \cdot \frac{|c|}{\text{avgdl}}\right)}$$
where $\text{TF}(t, c) = \text{TF}_{\text{body}}(t, c) + 0.5 \cdot \text{TF}_{\text{title}}(t, c)$.
- **Candidate Depth:** Top-10 chunks.

### D. Reciprocal Rank Fusion (RRF)
- **Fusion Constant:** $k = 60$.
- **Formula:**
$$\text{RRF}(c) = \sum_{m \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + r_m(c)}$$
where $r_m(c)$ is the 1-based rank of chunk $c$ in retriever $m$'s candidate list.
- **Candidate Pool Size:** Top-20 unique fused chunks.

### E. Metadata-Aware Cross-Encoder Reranking
- **Model:** `BAAI/bge-reranker-v2-m3` (XLM-RoBERTa based cross-encoder).
- **Scoring Function:**
$$\text{Score}_{\text{final}}(q, c) = \text{Score}_{\text{CE}}(q, c) + \Delta_{\text{meta}}(c)$$
$$\Delta_{\text{meta}}(c) = \begin{cases} +0.08 & \text{if } c.\text{content\_type} = \text{"recommendation"} \\ 0.00 & \text{if } c.\text{content\_type} = \text{"supporting"} \end{cases}$$
- **Final Evidence Set:** Top-5 ranked chunks.

---

## 4. Evidence Traceability Contract

Every retrieved evidence chunk satisfies the schema contract:

```typescript
interface EvidenceChunk {
  rank: number;                  // 1-indexed final rank
  score: number;                 // Final combined ranking score
  chunk_id: string;              // e.g. "nice_ng136_1.4_c014"
  document_id: string;           // "nice_ng136" | "who_hypertension"
  document_name: string;         // Full official title
  organization: string;          // "NICE" | "WHO"
  source_url: string;            // Verification URL
  section_number: string | null; // e.g. "1.4", "3.1"
  section_title: string;         // Section title heading
  page_number: number;           // Primary PDF page number
  page_numbers: number[];        // All contributing physical PDF pages
  recommendation_ids: string[];  // e.g. ["1.4.1", "1.4.2", "1.4.3"]
  content_type: string;          // "recommendation" | "supporting"
  text: string;                  // Cleaned clinical text payload
  dense_score?: number;          // Cosine similarity
  reranker_score?: number;       // Raw cross-encoder prediction
  meta_boost?: number;           // Applied prior boost (+0.08 or 0.0)
}
```
