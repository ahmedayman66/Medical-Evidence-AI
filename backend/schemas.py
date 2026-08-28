"""
Pydantic API Schemas mirroring frozen Day 4 data contracts and SaaS extensions.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Incoming user clinical query request."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Clinical query in English or Arabic regarding adult hypertension guidelines.",
        examples=["What is the recommended first-line medication for hypertension in a 45-year-old non-Black patient?"],
    )
    request_id: Optional[str] = Field(
        default=None,
        description="Optional client-provided correlation ID.",
    )
    history: Optional[list[dict[str, str]]] = Field(
        default=None,
        description="Optional preceding conversation turns for contextual multi-turn memory.",
    )


class ClaimModel(BaseModel):
    """Clinical claim and its cited evidence chunk IDs."""

    claim: str = Field(..., description="Synthesized clinical claim text.")
    evidence_ids: list[str] = Field(..., description="Traceable chunk IDs supporting this claim.")


class CitationModel(BaseModel):
    """Human-readable citation derived exclusively from verified EvidenceChunk metadata."""

    evidence_id: str
    document_name: str
    organization: str
    section_number: Optional[str] = None
    section_title: str
    page_numbers: list[int]
    recommendation_ids: list[str]
    content_type: str = "recommendation"


class ConfidenceModel(BaseModel):
    """Qualitative calibrated confidence label."""

    level: str = Field(..., description="Calibrated level: 'high', 'medium', or 'low'.")
    reason: str = Field(..., description="Explanation of confidence calibration factors.")


class QueryResponse(BaseModel):
    """Full structured grounded answer response."""

    request_id: str
    status: str = Field(..., description="Outcome: answered, partially_supported, insufficient_evidence, out_of_scope, conflicting_evidence")
    answer: Optional[str] = None
    claims: list[ClaimModel] = Field(default_factory=list)
    citations: list[CitationModel] = Field(default_factory=list)
    confidence: Optional[ConfidenceModel] = None
    limitation: Optional[str] = None
    latency_ms: float = Field(..., description="Total end-to-end processing latency in milliseconds.")
    retrieval_confidence: Optional[dict[str, Any]] = None
    tenant_info: Optional[dict[str, Any]] = None


class EvidenceChunkModel(BaseModel):
    """Official traceable evidence chunk metadata and text."""

    rank: int = 1
    score: float
    chunk_id: str
    document_id: str
    document_name: str
    organization: str
    source_url: str
    section_number: Optional[str] = None
    section_title: str
    page_number: Optional[int] = None
    page_numbers: list[int]
    recommendation_ids: list[str]
    content_type: str
    text: str


class HealthResponse(BaseModel):
    """Basic service liveness response."""

    status: str = "ok"


class ReadinessResponse(BaseModel):
    """Service readiness probe response."""

    status: str = "ready"
    retriever_ready: bool = True
    generator_ready: bool = True
    artifacts_ready: bool = True
    version: str = "1.0.0"


# ============================================================
# PATIENT VIGNETTE & CASE ANALYZER SCHEMAS
# ============================================================

class PatientVignetteInput(BaseModel):
    """Structured patient case parameters."""

    age: int = Field(..., ge=18, le=120, description="Patient age in years.")
    systolic_bp: int = Field(..., ge=70, le=280, description="Systolic blood pressure (mmHg).")
    diastolic_bp: int = Field(..., ge=40, le=180, description="Diastolic blood pressure (mmHg).")
    is_abpm_or_hbpm: bool = Field(default=False, description="Whether BP was measured via ABPM/HBPM.")
    has_type2_diabetes: bool = Field(default=False, description="Patient has diagnosed Type 2 Diabetes.")
    is_black_african_or_caribbean: bool = Field(default=False, description="Patient is of Black African or African-Caribbean family origin.")
    has_target_organ_damage: bool = Field(default=False, description="Presence of LVH, retinopathy, microalbuminuria, etc.")
    has_established_cvd: bool = Field(default=False, description="History of CHD, stroke, TIA, or peripheral arterial disease.")
    has_renal_disease_or_ckd: bool = Field(default=False, description="Chronic kidney disease / eGFR < 60 mL/min/1.73m².")
    cvd_risk_10yr_percent: Optional[float] = Field(default=None, ge=0, le=100, description="10-year cardiovascular risk score (QRISK %).")
    potassium_mmol_l: Optional[float] = Field(default=None, ge=1.0, le=10.0, description="Serum potassium level (mmol/L).")
    current_treatment_step: int = Field(default=0, ge=0, le=4, description="Current treatment step (0=untreated, 1=Step 1, 2=Step 2, 3=Step 3).")
    is_pregnant: bool = Field(default=False, description="Whether patient is pregnant.")
    notes: Optional[str] = Field(default=None, description="Optional clinical scenario notes.")


class PatientVignetteResponse(BaseModel):
    """Clinical Decision Support output for a patient vignette."""

    bp_stage: str
    bp_stage_description: str
    treatment_indicated: bool
    recommended_step: int
    recommended_medications: list[str]
    medication_rationale: str
    target_bp: str
    target_rationale: str
    lifestyle_recommendations: list[str]
    nice_citations: list[CitationModel]
    who_citations: list[CitationModel]
    warning_flags: list[str] = Field(default_factory=list)
    latency_ms: float = 0.0


# ============================================================
# MULTI-GUIDELINE COMPARISON SCHEMAS
# ============================================================

class GuidelineComparisonResponse(BaseModel):
    """Side-by-side comparison of NICE vs WHO guidelines on a topic."""

    topic: str
    topic_description: str
    nice_recommendation: str
    who_recommendation: str
    consensus: list[str]
    differences: list[str]
    nice_citations: list[CitationModel] = Field(default_factory=list)
    who_citations: list[CitationModel] = Field(default_factory=list)
    clinical_takeaway: str


# ============================================================
# CUSTOM CORPORA & TENANT SCHEMAS
# ============================================================

class CorpusUploadResponse(BaseModel):
    organization_id: str
    corpus_id: str
    filename: str
    chunk_count: int
    status: str
    message: str = "Document successfully ingested and indexed into private tenant corpus."


class CorpusItemResponse(BaseModel):
    id: str
    name: str
    domain: str
    document_count: int
    chunk_count: int
    status: str
    created_at: str


# ============================================================
# MULTI-TENANT AUTH & ADMIN SCHEMAS
# ============================================================

class UserRegisterRequest(BaseModel):
    email: str = Field(..., description="Healthcare professional email address")
    password: str = Field(..., min_length=6, description="Password (at least 6 characters)")
    full_name: str = Field(..., description="Full Name and Medical Title")
    organization_name: str = Field(default="Clinical Medical Center", description="Hospital or Clinic Name")
    role: str = Field(default="clinician", description="Role: clinician or admin")


class UserLoginRequest(BaseModel):
    email: str = Field(..., description="User email")
    password: str = Field(..., description="User password")


class UserProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    organization_id: str
    organization_name: Optional[str] = "Clinical Practice"


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse


class AdminStatsResponse(BaseModel):
    total_users: int
    total_queries: int
    avg_latency_ms: float
    groundedness_rate: float = 100.0
    success_rate: float = 100.0
    total_organizations: int


class AdminUserItem(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: str
    organization_name: Optional[str] = None
    conversation_count: int = 0


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="Clinical Consultation", description="Chat conversation title")
    patient_mrn: Optional[str] = Field(default=None, description="Patient Medical Record Number (MRN)")
    patient_name: Optional[str] = Field(default=None, description="Patient Full Name or Tag")


class ConversationUpdateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=150, description="Updated conversation title")


class ConversationItemResponse(BaseModel):
    id: str
    title: str
    patient_mrn: Optional[str] = None
    patient_name: Optional[str] = None
    user_id: Optional[str] = None
    organization_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    message_count: int = 0


class MessageCreateRequest(BaseModel):
    role: str = Field(..., description="user or assistant")
    content: str = Field(..., description="Message text content")
    status: str = Field(default="answered")
    confidence_level: Optional[str] = None
    claims_json: Optional[str] = None
    citations_json: Optional[str] = None
    latency_ms: float = 0.0


class MessageItemResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    status: str = "answered"
    confidence_level: Optional[str] = None
    claims_json: Optional[str] = None
    citations_json: Optional[str] = None
    latency_ms: float = 0.0
    created_at: Optional[str] = None



# ============================================================
# SAAS API KEY & USAGE SCHEMAS
# ============================================================

class ApiKeyCreateRequest(BaseModel):
    owner_name: str = Field(..., min_length=2, max_length=100)
    organization: str = Field(..., min_length=2, max_length=100)
    tier: str = Field(default="clinical_pro", description="Tier: 'starter', 'clinical_pro', or 'enterprise'")


class ApiKeyResponse(BaseModel):
    key: str
    owner_name: str
    organization: str
    tier: str
    daily_quota: int
    created_at: str


class UsageStatsResponse(BaseModel):
    key_masked: str
    tier: str
    owner_name: str
    organization: str
    daily_quota: int
    queries_used_today: int
    remaining_quota: int
    total_queries: int
    avg_latency_ms: float


class ApiErrorDetail(BaseModel):
    """Structured error payload."""

    code: str
    message: str
    request_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardized top-level error response envelope."""

    error: ApiErrorDetail
