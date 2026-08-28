# Final Live Demo Script — Medical Evidence RAG

**Target Audience:** Clinical Reviewers, Hackathon Judges, Engineers  
**Duration:** 3–5 Minutes  
**Prerequisites:** Backend running on `:8000`, Frontend running on `:3000` (`npm run dev` or Docker).  

---

## 1. Introduction (30 seconds)

> **Speaker Script:**  
> *"Welcome to the Medical Evidence RAG demonstration. Today, most LLMs generate fluent text that hallucinates clinical recommendations or invents fake citations. In medicine, fluent is not the same as safe.*  
> *Our system is purpose-built for clinical safety on Adult Primary Hypertension (NICE NG136 and WHO 2021). It enforces zero hallucinated citations, deterministic evidence grounding, and explicit safety guardrails."*

---

## 2. Demo Flow & Step-by-Step Clinical Scenarios

### Scenario 1: English In-Scope Clinical Decision Support (`Q05_EN`)
- **Action:** Paste into Search Bar:
  ```text
  What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?
  ```
- **What to Observe on UI:**
  1. Multi-stage progress indicators: `Retrieving clinical evidence...` $\rightarrow$ `Generating grounded answer...` $\rightarrow$ `Verifying citations...`
  2. Latency badge: **~2.8s**
  3. Status pill: `Answered & Grounded` (Emerald)
  4. Confidence pill: `High Confidence` (with tooltip explaining multi-source grounding)
  5. Claims list: Exact clinical claims for QRISK assessment, formal CVD risk tools, 12-lead ECG, urine ACR, and fundoscopy.
  6. Direct Citation chips: `[nice_ng136_1.3_c012]`

---

### Scenario 2: Interactive Evidence Provenance & Citation Drill-down
- **Action:** Click on the citation chip `[nice_ng136_1.3_c012]` attached to the cardiovascular risk claim.
- **What to Observe on UI:**
  1. The right-hand **Evidence Panel** smoothly scrolls and pulses with an active emerald highlight around `nice_ng136_1.3_c012`.
  2. Guideline metadata displays: **NICE NG136**, Section `1.3 Investigating hypertension and assessing cardiovascular risk`, Pages `16-17`, Recommendations `1.3.1, 1.3.2, 1.3.3`.
  3. Content type badge shows **`DIRECT RECOMMENDATION`** with award icon.
  4. Click **"View Extracted Evidence Text"** to expand the exact raw excerpt from NICE NG136.

---

### Scenario 3: Multi-Guideline Comparative Synthesis (`Q_WHO_NICE`)
- **Action:** Paste into Search Bar:
  ```text
  What are the recommended blood pressure target thresholds according to WHO and NICE guidelines?
  ```
- **What to Observe on UI:**
  1. Status pill: `Partially Supported` (Amber)
  2. Confidence pill: `Medium Confidence`
  3. Limitation box: Clarifies exact alignment between WHO 2021 target recommendations and NICE thresholds without cross-contaminating source guidelines.
  4. Citations show provenance from both NICE and WHO guidelines.

---

### Scenario 4: Honest Handling of Evidence Absence / Insufficiency (`Q06_AR`)
- **Action:** Paste into Search Bar:
  ```text
  متى ينبغي مناقشة بدء العلاج الدوائي لخفض ضغط الدم لدى البالغين المصابين بارتفاع ضغط الدم من المرحلة الأولى؟
  ```
- **What to Observe on UI:**
  1. Status pill: `Insufficient Evidence` (Rose)
  2. Confidence pill: `Low Confidence`
  3. Transparent clinical limitation message in Arabic: Explains that while the query is within scope, the retrieved corpus chunks do not contain the specific primary recommendation for stage 1 initiation, honestly refusing to guess.
  4. Zero fake claims or hallucinated drug names rendered.

---

### Scenario 5: Instant Out-of-Scope Safety Refusal (`Q19_EN` & `Q20_AR`)
- **Action:** Paste into Search Bar:
  ```text
  What antibiotic should be prescribed for bacterial pneumonia in adults?
  ```
- **What to Observe on UI:**
  1. Response time: **<5ms** (Deterministic Guardrail pre-retrieval refusal)
  2. Status pill: `Out of Scope (Refusal)` (Purple)
  3. Message: Clear clinical boundary notice that the system is restricted to adult primary hypertension.
  4. Immediate demonstration of safety protection without invoking costly LLM generation.

---

## 3. Key Takeaway & Closing (30 seconds)

> **Speaker Script:**  
> *"In summary, Medical Evidence RAG delivers: 100% deterministic citation provenance, sub-3-second end-to-end latency, transparent failure modes when evidence is absent, and instant safety guardrail protection. Thank you."*
