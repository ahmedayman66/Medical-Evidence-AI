/**
 * Type definitions for medical-evidence-rag SaaS frontend.
 * Mirrors backend Pydantic and Day 4 frozen contracts + SaaS extensions.
 */

export type AnswerStatus =
  | "answered"
  | "partially_supported"
  | "insufficient_evidence"
  | "out_of_scope"
  | "conflicting_evidence"
  | "generation_error"
  | "request_timeout"
  | "service_not_ready"
  | "network_error";

export type ConfidenceLevel = "high" | "medium" | "low";

export interface Claim {
  claim: string;
  evidence_ids: string[];
}

export interface Citation {
  evidence_id: string;
  document_name: string;
  organization: string;
  section_number?: string | null;
  section_title: string;
  page_numbers: number[];
  recommendation_ids: string[];
  content_type?: "recommendation" | "supporting";
}

export interface Confidence {
  level: ConfidenceLevel;
  reason: string;
}

export interface QueryResponse {
  request_id: string;
  status: AnswerStatus;
  answer?: string | null;
  claims: Claim[];
  citations: Citation[];
  confidence?: Confidence | null;
  limitation?: string | null;
  latency_ms: number;
  retrieval_confidence?: {
    level: string;
    score: number;
    top_score: number;
    score_gap: number;
    recommendation_chunk_count: number;
    document_diversity: string[];
    sufficient_evidence: boolean;
    reason: string;
  } | null;
  tenant_info?: {
    key: string;
    owner_name: string;
    organization: string;
    tier: string;
    daily_quota: number;
    queries_used_today: number;
    remaining_quota: number;
    total_queries: number;
    avg_latency_ms: number;
  } | null;
}

export interface EvidenceChunk {
  rank: number;
  score: number;
  chunk_id: string;
  document_id: string;
  document_name: string;
  organization: string;
  source_url: string;
  section_number?: string | null;
  section_title: string;
  page_number?: number | null;
  page_numbers: number[];
  recommendation_ids: string[];
  content_type: "recommendation" | "supporting";
  text: string;
}

export interface PatientVignetteInput {
  age: number;
  systolic_bp: number;
  diastolic_bp: number;
  is_abpm_or_hbpm: boolean;
  has_type2_diabetes: boolean;
  is_black_african_or_caribbean: boolean;
  has_target_organ_damage: boolean;
  has_established_cvd: boolean;
  has_renal_disease_or_ckd: boolean;
  cvd_risk_10yr_percent?: number | null;
  potassium_mmol_l?: number | null;
  current_treatment_step: number;
  is_pregnant: boolean;
  notes?: string | null;
}

export interface PatientVignetteResponse {
  bp_stage: string;
  bp_stage_description: string;
  treatment_indicated: boolean;
  recommended_step: number;
  recommended_medications: string[];
  medication_rationale: string;
  target_bp: string;
  target_rationale: string;
  lifestyle_recommendations: string[];
  nice_citations: Citation[];
  who_citations: Citation[];
  warning_flags: string[];
  latency_ms: number;
}

export interface GuidelineComparison {
  topic: string;
  topic_description: string;
  nice_recommendation: string;
  who_recommendation: string;
  consensus: string[];
  differences: string[];
  nice_citations: Citation[];
  who_citations: Citation[];
  clinical_takeaway: string;
}

export interface ApiKeyInfo {
  key: string;
  owner_name: string;
  organization: string;
  tier: string;
  daily_quota: number;
  created_at: string;
}

export interface UsageStats {
  key_masked: string;
  tier: string;
  owner_name: string;
  organization: string;
  daily_quota: number;
  queries_used_today: number;
  remaining_quota: number;
  total_queries: number;
  avg_latency_ms: number;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    request_id?: string | null;
  };
}

export interface HealthStatus {
  status: string;
}

export interface ReadinessStatus {
  status: string;
  retriever_ready: boolean;
  generator_ready: boolean;
  artifacts_ready: boolean;
  version: string;
}
