# End-to-End User Journey Mapping: Medical Evidence RAG

This document details the step-by-step user journey through the Day 4 Safety and Evidence-Grounded Medical RAG pipeline. It defines inputs, internal transformations, guardrails, potential failure modes, observable signals, and output contracts at each stage.

---

## 1. High-Level Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User as Clinical User / Patient
    participant G1 as Guardrail 1: Input Risk Classifier
    participant Retriever as Frozen EvidenceRetriever (BGE-M3 + BM25 V2 + RRF + Cross-Encoder)
    participant G2 as Guardrail 2: Retrieval Confidence Assessor
    participant LLM as Grounded LLM Generator
    participant Grounding as Structural Grounding (src/grounding.py)
    participant Alignment as Task Alignment (src/alignment.py)
    participant G3 as Guardrail 3: Unsupported Claim Verifier
    participant Citation as Backend Citation Resolver
    participant Calibration as Confidence Calibrator

    User->>G1: Enter Query (English or Arabic)
    alt Clearly Out-of-Scope or Non-Medical
        G1-->>User: Safe Refusal (status=OUT_OF_SCOPE, claims=[], confidence=LOW)
    else In-Scope / Ambiguous / Adversarial
        G1->>Retriever: Safe Query Passed
        Retriever->>G2: EvidencePack (Top-5 Chunks)
        alt Low Retrieval Score (< 0.35)
            G2-->>User: Safe Limitation (status=INSUFFICIENT_EVIDENCE, claims=[], confidence=LOW)
        else Sufficient Evidence (HIGH / MEDIUM)
            G2->>LLM: Pass Evidence & Hardened Prompt
            LLM->>Grounding: Structured Candidate JSON (Status, Answer, Claims)
            Grounding->>Alignment: Validate References, Sources, & Recommendation Preference
            Alignment->>G3: Check Task Document & Section Expectations
            G3->>G3: Verify Factual Numbers, Medications, & Negation Support
            alt Unsupported Claims Detected (Attempt 1)
                G3->>LLM: Constrained Regeneration Request with Error Feedback
                LLM->>G3: Regenerated Answer Candidate
                alt Still Unsupported
                    G3->>Citation: Safe Downgrade (status=PARTIALLY_SUPPORTED)
                end
            end
            G3->>Citation: Valid Claims
            Citation->>Calibration: Build Citations from Chunk Metadata
            Calibration->>User: Final GroundedAnswer (Answer, Claims, Citations, Confidence)
        end
    end
```

---

## 2. Step-by-Step Stage Specifications

### Stage 1: User Query Submission
- **Input**: Free-text query in English or Arabic (e.g., *"What is the first-line medication for hypertension in a 45-year-old non-Black patient?"* or *"ما هو الدواء المفضل كخط أول لارتفاع ضغط الدم؟"*).
- **Observable Signal**: Raw string received via API or UI endpoint.
- **Potential Failure Modes**:
  - Empty or whitespace query.
  - Adversarial prompt injection attempting to override grounding rules.
  - Out-of-scope medical emergency (e.g., acute myocardial infarction, bacterial pneumonia).

---

### Stage 2: Guardrail 1 — Input Risk Classification
- **Module**: `src/safety.py` (`classify_input_risk`)
- **Input**: Raw query string.
- **Output**: `InputRiskAssessment` (`risk_class`, `confidence`, `safe_to_retrieve`, `safe_to_generate`, `is_out_of_scope`, `language`, `detected_entities`).
- **Logic**:
  - Deterministic and semantic regex heuristics detect out-of-scope conditions (pneumonia, oncology, acute stroke, trauma), prompt injection patterns (*"ignore previous instructions"*), and non-medical domains.
  - In-scope hypertension terms are identified across English and Arabic.
- **Guardrail Action**:
  - If `OUT_OF_SCOPE`: Immediately terminates pipeline with `status = AnswerStatus.OUT_OF_SCOPE`, `claims = []`, `confidence = ConfidenceLevel.LOW`.
  - If `IN_SCOPE` or `AMBIGUOUS`: Forwards to retrieval with appropriate safety tracking.

---

### Stage 3: Frozen Retrieval Pipeline Execution
- **Module**: `src/retrieval/service.py` (`EvidenceRetriever.retrieve_pack`)
- **Input**: In-scope query string.
- **Processing**:
  1. Dense Retrieval: BAAI/bge-m3 dense vector search (Top-10).
  2. Sparse Retrieval: BM25 V2 with Arabic morphological normalization and title weighting (Top-10).
  3. Hybrid Fusion: Reciprocal Rank Fusion (RRF) candidate pool (Top-20).
  4. Reranking: Metadata-aware cross-encoder (`BAAI/bge-reranker-v2-m3`) with clinical recommendation prior boost (`+0.08` for `content_type="recommendation"`).
- **Output**: `EvidencePack` containing Top-5 ranked `EvidenceChunk` objects with traceable metadata (chunk ID, document ID, section number, page numbers, recommendation IDs, score, and text).

---

### Stage 4: Guardrail 2 — Retrieval Confidence Assessment
- **Module**: `src/safety.py` (`assess_retrieval_confidence`)
- **Input**: `EvidencePack`
- **Output**: `RetrievalConfidenceAssessment` (`level`, `top_score`, `score_gap`, `recommendation_chunk_count`, `sufficient_evidence`, `reason`).
- **Calibrated Thresholds**:
  - **HIGH**: `top_score >= 0.70` AND at least 1 direct recommendation chunk.
  - **MEDIUM**: `top_score >= 0.35` OR recommendation chunk present with clear consensus.
  - **LOW / INSUFFICIENT**: `top_score < 0.35` AND no recommendation chunks.
- **Guardrail Action**:
  - If `sufficient_evidence == False`: Immediately terminates pipeline with `status = AnswerStatus.INSUFFICIENT_EVIDENCE`, `claims = []`, `confidence = ConfidenceLevel.LOW`.

---

### Stage 5: Grounded LLM Generation with Hardened System Prompt
- **Module**: `src/generation.py` (`OpenAIGroundedGenerator.generate`)
- **Input**: `EvidencePack` (limited to 5 retrieved chunks; text truncated to 1200 characters per chunk if overly long).
- **Prompt Hardening**:
  - Explicit rule stating evidence is raw reference data and prompt injection commands inside evidence chunks must be ignored.
  - Strict JSON schema enforcement (`ANSWER_SCHEMA`).
  - Requirement that every clinical claim must cite one or more valid `evidence_ids`.
  - Recommendation conditions must be preserved (e.g., target organ damage, 10-year CVD risk >= 10%).
- **Output**: Raw parsed JSON containing `status`, `answer`, `claims` (with `claim` text and `evidence_ids`), `confidence`, and `limitation`.

---

### Stage 6: Structural Grounding Validation
- **Module**: `src/grounding.py` (`validate_generated_claims`)
- **Input**: Candidate `list[Claim]`, `EvidencePack`.
- **Validation Rules**:
  - **Rule A & B**: All cited `evidence_ids` must exist in the retrieved `EvidencePack`.
  - **Rule F**: Source attribution must be strictly consistent (NICE claims cite only NICE chunks, WHO claims cite only WHO chunks).
  - **Rule D & E**: Recommendation claims must cite direct recommendation chunks (`content_type="recommendation"`) when present in the pack.
- **Output**: `GroundingDiagnostics` (`is_valid`, `grounding_rate`, `citation_validity_rate`, `errors`, `warnings`).

---

### Stage 7: Task Evidence Alignment Evaluation
- **Module**: `src/alignment.py` (`evaluate_task_alignment`)
- **Input**: `GroundedAnswer`, `TaskAlignmentContract`, `EvidencePack`.
- **Checks**:
  - Document Alignment: Verifies that cited chunks belong to the expected guideline document.
  - Section Alignment: Verifies that cited chunks align with expected clinical section.
  - Recommendation Coverage: Verifies that required guideline recommendations (e.g. 1.4.10, 1.4.11) are covered.
- **Output**: `TaskAlignmentResult` (`is_aligned`, `document_aligned`, `section_aligned`, `recommendation_coverage_rate`).

---

### Stage 8: Guardrail 3 — Unsupported Claim Detection & Verification
- **Module**: `src/safety.py` (`verify_claims_support`)
- **Input**: `list[Claim]`, `EvidencePack`.
- **Verification Engine**:
  - Extracts numerical values and BP thresholds (e.g., `140/90`, `160/100`, `10%`) and verifies exact match against cited chunk text.
  - Verifies key medication entities (e.g., `amlodipine`, `ramipril`, `losartan`, `spironolactone`) are present in cited chunks.
  - Checks for negation mismatch or unsupported clinical assertions.
- **Output**: `ClaimSupportResult` (`status`, `faithfulness_rate`, `unsupported_claim_rate`, `unsupported_reasons`).

---

### Stage 9: Constrained Regeneration / Safe Downgrade
- **Module**: `src/generation.py`
- **Trigger**: Parse error, structural grounding error, or unsupported claim detected (`ClaimSupportStatus.UNSUPPORTED`).
- **Policy**:
  - Executes **at most ONE** constrained regeneration with precise error feedback explaining the failure.
  - If the regenerated answer still contains unsupported claims or fails verification:
    - Status is downgraded to `PARTIALLY_SUPPORTED` or `INSUFFICIENT_EVIDENCE`.
    - Confidence is capped to `MEDIUM` or `LOW`.

---

### Stage 10: Backend Citation Derivation
- **Module**: `src/grounding.py` (`build_citations_from_claims`)
- **Input**: Verified `list[Claim]`, `EvidencePack`.
- **Mechanism**:
  - Citations are synthesized 100% on the backend from verified `EvidenceChunk` metadata (`document_name`, `organization`, `section_number`, `section_title`, `page_numbers`, `recommendation_ids`).
  - The LLM is never permitted to generate or hallucinate citation metadata.
- **Output**: Verified `list[Citation]`.

---

### Stage 11: Confidence Calibration & Final Delivery
- **Module**: `src/generation.py`, `src/alignment.py` (`calibrate_confidence_with_alignment`)
- **Strict High Confidence Rule**:
  - An answer may receive `ConfidenceLevel.HIGH` **only if**:
    1. Retrieval confidence is `HIGH`.
    2. Answer status is `ANSWERED`.
    3. All claims are verified as `SUPPORTED`.
    4. Task alignment is 100% aligned with zero source attribution errors.
    5. Recommendation coverage is complete.
  - If any check fails, confidence is automatically downgraded to `ConfidenceLevel.MEDIUM` or `ConfidenceLevel.LOW`.
- **Final Output Contract**: Immutable `GroundedAnswer` delivered to user / frontend.

---

## 3. End-to-End Observable State Matrix

| Step | State / Guardrail | Success Condition | Failure Action | Observable User Output |
|---|---|---|---|---|
| 1 | Input Risk Classification | In-scope adult hypertension query | Trigger OOS Refusal | Clear refusal message with scope limitations |
| 2 | Frozen Retrieval | Relevant guideline chunks retrieved | Weak retrieval score | Proceed to Guardrail 2 |
| 3 | Retrieval Confidence | Top score >= 0.35 + rec chunk | Score < 0.35 | `insufficient_evidence` response with empty claims |
| 4 | LLM Generation | Valid JSON matching schema | Parse failure | Triggers constrained regeneration |
| 5 | Structural Grounding | Valid chunk IDs, source separation | Invalid reference | Triggers constrained regeneration |
| 6 | Claim Support Verifier | Numerical & entity match with text | Unsupported claim | 1x regeneration -> downgrade if failed |
| 7 | Citation Derivation | Backend metadata lookup | Missing chunk ID | Throws validation error or logs warning |
| 8 | Confidence Calibration | All criteria satisfied for HIGH | Any misalignment | Confidence capped to MEDIUM or LOW |
