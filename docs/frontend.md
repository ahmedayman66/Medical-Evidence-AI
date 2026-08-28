# Medical Evidence RAG — Frontend Architecture & UI Guide

**Framework**: Next.js (App Router) + TypeScript + Vanilla CSS  
**Target Port**: `3000`  
**API Integration**: Typed REST Client ([frontend/lib/api.ts](file:///d:/Ai%20Hackathon/medical-evidence-rag/frontend/lib/api.ts))

---

## 1. Overview

The Medical Evidence RAG web frontend delivers a responsive interface for clinical practitioners to interact with hypertension clinical guidelines ([NICE NG136](https://www.nice.org.uk/guidance/ng136) and [WHO 2021](https://www.who.int/publications/i/item/9789240033986)).

### Key Features
1. **Interactive Claim-to-Evidence Provenance**: Every generated clinical claim displays interactive citation chips. Clicking a citation chip highlights and scrolls to the specific evidence card in the Evidence Panel.
2. **Dual English & Arabic Support with Automatic RTL**: Detects Arabic text input/output and dynamically switches text direction to Right-to-Left (RTL) using high-legibility Arabic typography (`IBM Plex Sans Arabic`).
3. **Multi-Stage Safety State Visualizations**: Renders 5 distinct safety statuses with semantic badges and visual cues (`ANSWERED`, `PARTIALLY_SUPPORTED`, `INSUFFICIENT_EVIDENCE`, `OUT_OF_SCOPE`, `CONFLICTING_EVIDENCE`).
4. **Calibrated Confidence Indicator**: Accurately displays `HIGH`, `MEDIUM`, or `LOW` calibrated confidence based strictly on backend verification.
5. **Guideline Content-Type Differentiation**: Visually distinguishes direct guideline recommendations (`content_type: recommendation`) from contextual rationale chunks (`content_type: supporting`).

---

## 2. Component Hierarchy

```
frontend/
├── app/
│   ├── layout.tsx         # Root layout with metadata and fonts
│   ├── page.tsx           # Home page orchestrator with responsive 2-column layout
│   └── globals.css        # Clinical design system tokens, animations, and RTL styles
├── components/
│   ├── Header.tsx         # Top bar with project branding & guideline badges (NICE/WHO)
│   ├── QueryInput.tsx     # Textarea, character counter, sample query pills, submit button
│   ├── AnswerCard.tsx     # Synthesized medical guidance, status pills, latency, limitations
│   ├── ClaimsList.tsx     # Atomic claim cards with interactive citation chips
│   ├── EvidencePanel.tsx  # Scrollable evidence drawer with metadata & expandable text
│   ├── StatusBadge.tsx    # AnswerStatus visual badge renderer
│   └── ConfidenceBadge.tsx# Calibrated confidence indicator
├── lib/
│   └── api.ts             # Strongly typed API client methods
└── types/
    └── index.ts           # TypeScript interfaces matching backend contracts
```

---

## 3. Supported Safety States

| Status | Badge Color | User Experience & Meaning |
|---|---|---|
| `answered` | Green | Full claim support verified against retrieved guideline chunks. High/Medium calibrated confidence. |
| `partially_supported` | Amber | Answer is grounded, but some clinical criteria or recommendations have partial coverage. Explicit limitation callout displayed. |
| `insufficient_evidence` | Rose/Red | Insufficient retrieved evidence in official guidelines to safely answer the clinical question. Empty claims list rendered with safe notice. |
| `out_of_scope` | Purple | Query falls outside adult primary hypertension (e.g. pneumonia, acute MI emergency triage). Safe refusal notice rendered. |
| `conflicting_evidence` | Amber/Cyan | Guideline variations detected between NICE and WHO (e.g. treatment initiation thresholds or monotherapy preferences). |

---

## 4. Local Development & Production Build

### Running Locally
```bash
cd frontend
npm install
npm run dev
```
The application will be accessible at `http://localhost:3000`.

### Production Build
```bash
cd frontend
npm run build
npm run start
```
Compiles a standalone, optimized Next.js production bundle.
