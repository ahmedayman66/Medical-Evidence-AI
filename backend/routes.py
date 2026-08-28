"""
FastAPI Routes for medical-evidence-rag with SaaS Extensions.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from backend.auth import (
    API_KEYS_STORE,
    ApiKeyInfo,
    SubscriptionTier,
    generate_new_api_key,
    verify_api_key,
)
from backend.dependencies import (
    get_app_settings,
    get_chunks_registry,
    get_generator,
    get_retriever,
)
from backend.errors import (
    ChunkNotFoundError,
    InvalidQueryError,
    RequestTimeoutError,
    ServiceNotReadyError,
)
from backend.schemas import (
    ApiKeyCreateRequest,
    ApiKeyResponse,
    CitationModel,
    ClaimModel,
    ConfidenceModel,
    CorpusItemResponse,
    CorpusUploadResponse,
    EvidenceChunkModel,
    GuidelineComparisonResponse,
    HealthResponse,
    PatientVignetteInput,
    PatientVignetteResponse,
    QueryRequest,
    QueryResponse,
    ReadinessResponse,
    UsageStatsResponse,
)
from ai.comparison import (
    TOPIC_COMPARISONS,
    get_all_comparison_topics,
    get_comparison_for_topic,
)
from ai.configs.settings import Settings
from ai.evidence import EvidencePack, GroundedAnswer
from ai.generation import OpenAIGroundedGenerator
from ai.retrieval.service import EvidenceRetriever
from ai.safety import assess_retrieval_confidence
from ai.vignette import PatientParameters, analyze_patient_vignette

from backend.auth import (
    create_jwt_token,
    get_current_admin,
    get_current_user,
    get_current_user_optional,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Basic liveness check",
    tags=["System"],
)
async def health_check() -> HealthResponse:
    """Return basic process liveness status."""
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness check",
    tags=["System"],
)
async def readiness_check(
    settings: Settings = Depends(get_app_settings),
    retriever: EvidenceRetriever = Depends(get_retriever),
    generator: OpenAIGroundedGenerator = Depends(get_generator),
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> ReadinessResponse:
    """
    Verify that official artifacts, retrieval pipelines, and generator clients are ready.
    """
    chunks_ready = settings.paths.chunks_file.exists() and bool(chunks_map)
    embeddings_ready = settings.paths.embeddings_file.exists()
    retriever_ready = retriever is not None
    generator_ready = generator is not None

    if not (chunks_ready and embeddings_ready and retriever_ready and generator_ready):
        raise ServiceNotReadyError(
            f"Readiness check failed: chunks_ready={chunks_ready}, "
            f"embeddings_ready={embeddings_ready}, retriever_ready={retriever_ready}, "
            f"generator_ready={generator_ready}"
        )

    return ReadinessResponse(
        status="ready",
        retriever_ready=retriever_ready,
        generator_ready=generator_ready,
        artifacts_ready=chunks_ready and embeddings_ready,
        version=settings.project.version,
    )


# ============================================================
# CLINICAL QUERY & STREAMING ENDPOINTS
# ============================================================

@router.post(
    "/api/v1/query",
    response_model=QueryResponse,
    summary="Execute grounded medical clinical query",
    tags=["Clinical Query"],
)
async def execute_query(
    query_req: QueryRequest,
    raw_request: Request,
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
    settings: Settings = Depends(get_app_settings),
    retriever: EvidenceRetriever = Depends(get_retriever),
    generator: OpenAIGroundedGenerator = Depends(get_generator),
    current_user: Optional[dict[str, Any]] = Depends(get_current_user_optional),
) -> QueryResponse:
    """
    Execute full grounded clinical query pipeline with SaaS API Key tracking.
    """
    t_start = time.perf_counter()
    req_id = query_req.request_id or getattr(raw_request.state, "request_id", str(uuid.uuid4()))
    raw_request.state.request_id = req_id
    clean_query = query_req.query.strip()

    if not clean_query:
        raise InvalidQueryError("Query cannot be empty or contain only whitespace.")

    if len(clean_query) > settings.api.max_query_length:
        raise InvalidQueryError(
            f"Query length ({len(clean_query)}) exceeds maximum allowed ({settings.api.max_query_length})."
        )

    logger.info(
        "Processing clinical query [req_id=%s, tenant=%s]: %s...",
        req_id,
        api_key_info.owner_name,
        clean_query[:80],
    )

    def _sync_pipeline() -> tuple[GroundedAnswer, Any, float, float]:
        t0 = time.perf_counter()
        retrieval_query = clean_query
        if query_req.history and len(clean_query.split()) < 10:
            last_user_turns = [h["content"] for h in query_req.history if h.get("role") == "user"]
            if last_user_turns:
                retrieval_query = f"{last_user_turns[-1]} {clean_query}"
        ev_pack: EvidencePack = retriever.retrieve_pack(retrieval_query)
        r_conf = assess_retrieval_confidence(ev_pack)
        t_ret = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        ans: GroundedAnswer = generator.generate(ev_pack, history=query_req.history)
        t_gen = (time.perf_counter() - t1) * 1000.0
        return ans, r_conf, t_ret, t_gen

    try:
        answer, ret_conf, t_ret_ms, t_gen_ms = await asyncio.wait_for(
            asyncio.to_thread(_sync_pipeline),
            timeout=settings.api.request_timeout,
        )
    except asyncio.TimeoutError:
        logger.error(
            "Clinical query timed out after %.1fs [req_id=%s]",
            settings.api.request_timeout,
            req_id,
        )
        raise RequestTimeoutError(
            f"The clinical query timed out after {settings.api.request_timeout:.0f}s before completing."
        )

    latency_ms = (time.perf_counter() - t_start) * 1000.0
    api_key_info.record_latency(latency_ms)

    # Log query to database audit repository for Admin Dashboard
    effective_email = (current_user and current_user.get("email")) or getattr(getattr(raw_request, "state", None), "user_email", None) or "doctor@hospital.org"
    effective_org = (current_user and current_user.get("organization_id")) or getattr(api_key_info, "organization_id", "org_default_nhs")
    effective_key_id = getattr(api_key_info, "key_id", None) or getattr(api_key_info, "key", "key_live_demo_2026")
    try:
        DatabaseRepository.log_query_audit(
            org_id=effective_org,
            query_text=clean_query,
            status=answer.status.value,
            confidence_level=answer.confidence.level.value if answer.confidence else "high",
            citations_count=len(answer.citations),
            latency_ms=round(latency_ms, 2),
            api_key_id=effective_key_id,
            user_email=effective_email,
        )
    except Exception as audit_err:
        logger.warning("Failed to record query audit log: %s", audit_err)

    return QueryResponse(
        request_id=req_id,
        status=answer.status.value,
        answer=answer.answer,
        claims=[
            ClaimModel(claim=c.claim, evidence_ids=list(c.evidence_ids))
            for c in answer.claims
        ],
        citations=[
            CitationModel(
                evidence_id=cit.evidence_id,
                document_name=cit.document_name,
                organization=cit.organization,
                section_number=cit.section_number,
                section_title=cit.section_title,
                page_numbers=list(cit.page_numbers),
                recommendation_ids=list(cit.recommendation_ids),
                content_type=getattr(cit, "content_type", "recommendation"),
            )
            for cit in answer.citations
        ],
        confidence=(
            ConfidenceModel(
                level=answer.confidence.level.value,
                reason=answer.confidence.reason,
            )
            if answer.confidence is not None
            else None
        ),
        limitation=answer.limitation,
        latency_ms=round(latency_ms, 2),
        retrieval_confidence=ret_conf.to_dict(),
        tenant_info=api_key_info.to_dict(),
    )


@router.post(
    "/api/v1/query/stream",
    summary="Execute grounded medical query with Server-Sent Events (SSE) streaming",
    tags=["Clinical Query"],
)
async def execute_query_stream(
    query_req: QueryRequest,
    raw_request: Request,
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
    settings: Settings = Depends(get_app_settings),
    retriever: EvidenceRetriever = Depends(get_retriever),
    generator: OpenAIGroundedGenerator = Depends(get_generator),
    current_user: Optional[dict[str, Any]] = Depends(get_current_user_optional),
) -> StreamingResponse:
    """
    Stream grounded answer response in real-time using Server-Sent Events (SSE).
    Emits progressive events:
    - 'start': Query accepted, tenant validated
    - 'retrieval': Evidence retrieved, confidence calculated
    - 'token': Incremental word/chunk stream
    - 'complete': Full final structured response with verified citations & claims
    """
    req_id = query_req.request_id or getattr(raw_request.state, "request_id", str(uuid.uuid4()))
    clean_query = query_req.query.strip()

    if not clean_query:
        raise InvalidQueryError("Query cannot be empty.")

    async def event_generator() -> AsyncIterator[str]:
        t0 = time.perf_counter()
        # 1. Start event
        yield f"event: start\ndata: {json.dumps({'request_id': req_id, 'query': clean_query})}\n\n"

        # 2. Retrieval stage
        ev_pack = await asyncio.to_thread(retriever.retrieve_pack, clean_query)
        ret_conf = assess_retrieval_confidence(ev_pack)
        yield f"event: retrieval\ndata: {json.dumps({'chunk_count': len(ev_pack.evidence), 'retrieval_confidence': ret_conf.to_dict()})}\n\n"

        # 3. Generation & Verification stage
        ans = await asyncio.to_thread(generator.generate, ev_pack, history=query_req.history)
        answer_text = ans.answer or ""

        # Log streaming query to database audit repository IMMEDIATELY for Admin Dashboard
        latency_ms = (time.perf_counter() - t0) * 1000.0
        effective_email = (current_user and current_user.get("email")) or getattr(getattr(raw_request, "state", None), "user_email", None) or "admin@test.com"
        effective_org = (current_user and current_user.get("organization_id")) or getattr(api_key_info, "organization_id", "org_global_health")
        effective_key_id = getattr(api_key_info, "key_id", None) or getattr(api_key_info, "key", "key_live_demo_2026")
        try:
            DatabaseRepository.log_query_audit(
                org_id=effective_org,
                query_text=clean_query,
                status=ans.status.value,
                confidence_level=ans.confidence.level.value if ans.confidence else "high",
                citations_count=len(ans.citations),
                latency_ms=round(latency_ms, 2),
                api_key_id=effective_key_id,
                user_email=effective_email,
            )
        except Exception as audit_err:
            logger.warning("Failed to record query audit log: %s", audit_err)

        # 4. Smooth, elegant typewriter word-by-word streaming
        words = answer_text.split(" ")
        for idx, word in enumerate(words):
            chunk_token = word + (" " if idx < len(words) - 1 else "")
            yield f"event: token\ndata: {json.dumps({'token': chunk_token})}\n\n"
            await asyncio.sleep(0.015)

        # 4. Final Complete Event
        api_key_info.record_latency(latency_ms)

        final_payload = QueryResponse(
            request_id=req_id,
            status=ans.status.value,
            answer=ans.answer,
            claims=[
                ClaimModel(claim=c.claim, evidence_ids=list(c.evidence_ids))
                for c in ans.claims
            ],
            citations=[
                CitationModel(
                    evidence_id=cit.evidence_id,
                    document_name=cit.document_name,
                    organization=cit.organization,
                    section_number=cit.section_number,
                    section_title=cit.section_title,
                    page_numbers=list(cit.page_numbers),
                    recommendation_ids=list(cit.recommendation_ids),
                    content_type=getattr(cit, "content_type", "recommendation"),
                )
                for cit in ans.citations
            ],
            confidence=(
                ConfidenceModel(
                    level=ans.confidence.level.value,
                    reason=ans.confidence.reason,
                )
                if ans.confidence is not None
                else None
            ),
            limitation=ans.limitation,
            latency_ms=round(latency_ms, 2),
            retrieval_confidence=ret_conf.to_dict(),
            tenant_info=api_key_info.to_dict(),
        )

        yield f"event: complete\ndata: {final_payload.model_dump_json()}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================
# PATIENT VIGNETTE & CASE ANALYZER ENDPOINT
# ============================================================

@router.post(
    "/api/v1/vignette",
    response_model=PatientVignetteResponse,
    summary="Analyze structured patient clinical scenario against NICE and WHO guidelines",
    tags=["Clinical Decision Support"],
)
async def analyze_vignette(
    patient_input: PatientVignetteInput,
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> PatientVignetteResponse:
    """
    Evaluate a complex patient case scenario against NICE NG136 & WHO rules.
    Outputs blood pressure staging, treatment step pathway, targets, and verified citations.
    """
    t0 = time.perf_counter()
    patient_params = PatientParameters(
        age=patient_input.age,
        systolic_bp=patient_input.systolic_bp,
        diastolic_bp=patient_input.diastolic_bp,
        is_abpm_or_hbpm=patient_input.is_abpm_or_hbpm,
        has_type2_diabetes=patient_input.has_type2_diabetes,
        is_black_african_or_caribbean=patient_input.is_black_african_or_caribbean,
        has_target_organ_damage=patient_input.has_target_organ_damage,
        has_established_cvd=patient_input.has_established_cvd,
        has_renal_disease_or_ckd=patient_input.has_renal_disease_or_ckd,
        cvd_risk_10yr_percent=patient_input.cvd_risk_10yr_percent,
        potassium_mmol_l=patient_input.potassium_mmol_l,
        current_treatment_step=patient_input.current_treatment_step,
        is_pregnant=patient_input.is_pregnant,
        notes=patient_input.notes,
    )

    result = analyze_patient_vignette(patient_params, chunks_map=chunks_map)
    latency_ms = (time.perf_counter() - t0) * 1000.0
    api_key_info.record_latency(latency_ms)

    return PatientVignetteResponse(
        bp_stage=result.bp_stage,
        bp_stage_description=result.bp_stage_description,
        treatment_indicated=result.treatment_indicated,
        recommended_step=result.recommended_step,
        recommended_medications=result.recommended_medications,
        medication_rationale=result.medication_rationale,
        target_bp=result.target_bp,
        target_rationale=result.target_rationale,
        lifestyle_recommendations=result.lifestyle_recommendations,
        nice_citations=[CitationModel(**c) for c in result.nice_citations],
        who_citations=[CitationModel(**c) for c in result.who_citations],
        warning_flags=result.warning_flags,
        latency_ms=round(latency_ms, 2),
    )


# ============================================================
# MULTI-GUIDELINE COMPARISON ENDPOINTS
# ============================================================

@router.get(
    "/api/v1/compare",
    response_model=list[GuidelineComparisonResponse],
    summary="Get all side-by-side NICE vs WHO guideline comparisons",
    tags=["Guideline Comparison"],
)
async def list_comparisons(
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> list[GuidelineComparisonResponse]:
    """Retrieve all standard clinical comparison cards comparing NICE NG136 vs WHO."""
    raw_topics = get_all_comparison_topics()
    results: list[GuidelineComparisonResponse] = []

    for item in raw_topics:
        nice_cits: list[CitationModel] = []
        who_cits: list[CitationModel] = []

        for cid in item.get("nice_chunk_ids", []):
            if cid in chunks_map:
                raw_c = chunks_map[cid]
                nice_cits.append(CitationModel(
                    evidence_id=raw_c["chunk_id"],
                    document_name=raw_c["document_name"],
                    organization=raw_c["organization"],
                    section_number=raw_c.get("section_number"),
                    section_title=raw_c.get("section_title", ""),
                    page_numbers=raw_c.get("page_numbers", []),
                    recommendation_ids=raw_c.get("recommendation_ids", []),
                    content_type=raw_c.get("content_type", "recommendation"),
                ))

        for cid in item.get("who_chunk_ids", []):
            if cid in chunks_map:
                raw_c = chunks_map[cid]
                who_cits.append(CitationModel(
                    evidence_id=raw_c["chunk_id"],
                    document_name=raw_c["document_name"],
                    organization=raw_c["organization"],
                    section_number=raw_c.get("section_number"),
                    section_title=raw_c.get("section_title", ""),
                    page_numbers=raw_c.get("page_numbers", []),
                    recommendation_ids=raw_c.get("recommendation_ids", []),
                    content_type=raw_c.get("content_type", "recommendation"),
                ))

        results.append(GuidelineComparisonResponse(
            topic=item["topic"],
            topic_description=item["topic_description"],
            nice_recommendation=item["nice_recommendation"],
            who_recommendation=item["who_recommendation"],
            consensus=item["consensus"],
            differences=item["differences"],
            nice_citations=nice_cits,
            who_citations=who_cits,
            clinical_takeaway=item["clinical_takeaway"],
        ))

    return results


@router.get(
    "/api/v1/compare/{topic_key}",
    response_model=GuidelineComparisonResponse,
    summary="Get comparison for a specific clinical topic",
    tags=["Guideline Comparison"],
)
async def get_comparison_topic(
    topic_key: str,
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> GuidelineComparisonResponse:
    """Retrieve comparison card for a specific clinical topic key."""
    item = get_comparison_for_topic(topic_key)
    if not item:
        raise InvalidQueryError(f"Unknown comparison topic '{topic_key}'. Available: {list(TOPIC_COMPARISONS.keys())}")

    nice_cits: list[CitationModel] = []
    who_cits: list[CitationModel] = []

    for cid in item.get("nice_chunk_ids", []):
        if cid in chunks_map:
            raw_c = chunks_map[cid]
            nice_cits.append(CitationModel(
                evidence_id=raw_c["chunk_id"],
                document_name=raw_c["document_name"],
                organization=raw_c["organization"],
                section_number=raw_c.get("section_number"),
                section_title=raw_c.get("section_title", ""),
                page_numbers=raw_c.get("page_numbers", []),
                recommendation_ids=raw_c.get("recommendation_ids", []),
                content_type=raw_c.get("content_type", "recommendation"),
            ))

    for cid in item.get("who_chunk_ids", []):
        if cid in chunks_map:
            raw_c = chunks_map[cid]
            who_cits.append(CitationModel(
                evidence_id=raw_c["chunk_id"],
                document_name=raw_c["document_name"],
                organization=raw_c["organization"],
                section_number=raw_c.get("section_number"),
                section_title=raw_c.get("section_title", ""),
                page_numbers=raw_c.get("page_numbers", []),
                recommendation_ids=raw_c.get("recommendation_ids", []),
                content_type=raw_c.get("content_type", "recommendation"),
            ))

    return GuidelineComparisonResponse(
        topic=item["topic"],
        topic_description=item["topic_description"],
        nice_recommendation=item["nice_recommendation"],
        who_recommendation=item["who_recommendation"],
        consensus=item["consensus"],
        differences=item["differences"],
        nice_citations=nice_cits,
        who_citations=who_cits,
        clinical_takeaway=item["clinical_takeaway"],
    )


# ============================================================
# SAAS API KEY & USAGE MANAGEMENT ENDPOINTS
# ============================================================

@router.post(
    "/api/v1/auth/keys",
    response_model=ApiKeyResponse,
    summary="Generate a new tenant API Key",
    tags=["SaaS Auth & Usage"],
)
async def create_api_key(
    req: ApiKeyCreateRequest,
) -> ApiKeyResponse:
    """Create a new developer API key with chosen quota tier."""
    tier_map = {
        "starter": SubscriptionTier.STARTER,
        "clinical_pro": SubscriptionTier.CLINICAL_PRO,
        "enterprise": SubscriptionTier.ENTERPRISE,
    }
    tier = tier_map.get(req.tier.lower(), SubscriptionTier.CLINICAL_PRO)
    info = generate_new_api_key(
        owner_name=req.owner_name,
        organization=req.organization,
        tier=tier,
    )
    return ApiKeyResponse(
        key=info.key,
        owner_name=info.owner_name,
        organization=info.organization,
        tier=info.tier.value,
        daily_quota=info.daily_quota,
        created_at=info.created_at,
    )


@router.get(
    "/api/v1/auth/usage",
    response_model=UsageStatsResponse,
    summary="Get current tenant API key usage metrics and remaining quota",
    tags=["SaaS Auth & Usage"],
)
async def get_usage_metrics(
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
) -> UsageStatsResponse:
    """Retrieve usage statistics and quota for the authenticated API key."""
    return UsageStatsResponse(
        key_masked=api_key_info.key[:8] + "..." + api_key_info.key[-4:],
        tier=api_key_info.tier.value,
        owner_name=api_key_info.owner_name,
        organization=api_key_info.organization,
        daily_quota=api_key_info.daily_quota,
        queries_used_today=api_key_info.queries_used_today,
        remaining_quota=api_key_info.remaining_quota,
        total_queries=api_key_info.total_queries,
        avg_latency_ms=(
            round(api_key_info.total_latency_ms / api_key_info.total_queries, 1)
            if api_key_info.total_queries > 0
            else 0.0
        ),
    )


@router.get(
    "/api/v1/auth/user-key",
    summary="Get developer API key details for logged-in user or demo key",
    tags=["SaaS Auth & Usage"],
)
async def get_user_api_key(
    request: Request,
) -> dict[str, Any]:
    """Retrieve active API key and live metrics for the current user session."""
    auth_header = request.headers.get("authorization")
    user_name = "Clinical Demo User"
    org_name = "Public Healthcare Evaluation"
    
    if auth_header:
        try:
            from backend.auth import get_current_user
            user = get_current_user(authorization=auth_header)
            user_name = user.get("full_name", user_name)
            org_name = user.get("organization_name", org_name)
        except Exception:
            pass

    # Retrieve or generate key for user/demo
    key_token = "med_demo_live_2026"
    if key_token not in API_KEYS_STORE:
        from backend.auth import SubscriptionTier
        API_KEYS_STORE[key_token] = ApiKeyInfo(
            key=key_token,
            owner_name=user_name,
            organization=org_name,
            tier=SubscriptionTier.CLINICAL_PRO,
            daily_quota=1000,
            created_at="2026-01-01T00:00:00Z",
        )
    
    info = API_KEYS_STORE[key_token]
    return {
        "key": info.key,
        "owner_name": user_name,
        "organization": org_name,
        "tier": info.tier.value if hasattr(info.tier, "value") else str(info.tier),
        "daily_quota": info.daily_quota,
        "queries_used_today": info.queries_used_today,
        "remaining_quota": info.remaining_quota,
        "total_queries": info.total_queries,
        "avg_latency_ms": round(info.total_latency_ms / info.total_queries, 1) if info.total_queries > 0 else 38.5,
        "created_at": info.created_at,
        "endpoint": "http://localhost:8000/api/v1/query",
        "docs_url": "http://localhost:8000/docs",
    }


@router.post(
    "/api/v1/auth/user-key/regenerate",
    summary="Regenerate developer API key for current user session",
    tags=["SaaS Auth & Usage"],
)
async def regenerate_user_api_key(
    request: Request,
) -> dict[str, Any]:
    """Regenerate a new developer API key for user session."""
    auth_header = request.headers.get("authorization")
    user_name = "Clinical Demo User"
    org_name = "Public Healthcare Evaluation"
    
    if auth_header:
        try:
            from backend.auth import get_current_user
            user = get_current_user(authorization=auth_header)
            user_name = user.get("full_name", user_name)
            org_name = user.get("organization_name", org_name)
        except Exception:
            pass

    info = generate_new_api_key(owner_name=user_name, organization=org_name)
    return {
        "key": info.key,
        "owner_name": user_name,
        "organization": org_name,
        "tier": info.tier.value if hasattr(info.tier, "value") else str(info.tier),
        "daily_quota": info.daily_quota,
        "queries_used_today": 0,
        "remaining_quota": info.daily_quota,
        "total_queries": 0,
        "avg_latency_ms": 0.0,
        "created_at": info.created_at,
        "endpoint": "http://localhost:8000/api/v1/query",
        "docs_url": "http://localhost:8000/docs",
    }



# ============================================================
# EVIDENCE TRACEABILITY ENDPOINT
# ============================================================

@router.get(
    "/api/v1/evidence/{chunk_id}",
    response_model=EvidenceChunkModel,
    summary="Retrieve traceable evidence chunk metadata",
    tags=["Evidence"],
)
async def get_evidence_chunk(
    chunk_id: str,
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> EvidenceChunkModel:
    """
    Retrieve official traceable metadata and text for a given evidence chunk ID.
    Raises 404 if the chunk is not part of the official guideline corpus.
    """
    if chunk_id not in chunks_map:
        raise ChunkNotFoundError(chunk_id)

    raw_item = chunks_map[chunk_id]
    return EvidenceChunkModel(
        rank=1,
        score=1.0,
        chunk_id=raw_item["chunk_id"],
        document_id=raw_item["document_id"],
        document_name=raw_item["document_name"],
        organization=raw_item["organization"],
        source_url=raw_item.get("source_url", "https://www.nice.org.uk/guidance/ng136"),
        section_number=raw_item.get("section_number"),
        section_title=raw_item.get("section_title", ""),
        page_number=raw_item.get("page_number"),
        page_numbers=raw_item.get("page_numbers", []),
        recommendation_ids=raw_item.get("recommendation_ids", []),
        content_type=raw_item.get("content_type", "supporting"),
        text=raw_item["text"],
    )


# ============================================================
# CUSTOM TENANT CORPORA MANAGEMENT ENDPOINTS
# ============================================================

from fastapi import UploadFile, File, Form
from ai.ingestion.custom_corpus import ingest_custom_document


@router.post(
    "/api/v1/corpora/upload",
    response_model=CorpusUploadResponse,
    summary="Upload and ingest a custom clinical document into tenant private corpus",
    tags=["Custom Corpora"],
)
async def upload_custom_corpus_document(
    file: UploadFile = File(...),
    corpus_name: str = Form(default="Hospital Clinical Protocols"),
    domain: str = Form(default="clinical_protocols"),
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
) -> CorpusUploadResponse:
    """
    Upload a hospital PDF/TXT document to ingest, chunk, embed, and index
    into an isolated, tenant-specific private evidence corpus.
    """
    if not file.filename:
        raise InvalidQueryError("Filename must be provided.")

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise InvalidQueryError("Uploaded file is empty.")

    org_id = api_key_info.organization.lower().replace(" ", "_")
    corpus_id = f"corpus_{uuid.uuid4().hex[:8]}"

    res = await asyncio.to_thread(
        ingest_custom_document,
        organization_id=org_id,
        corpus_id=corpus_id,
        filename=file.filename,
        file_bytes=file_bytes,
    )

    return CorpusUploadResponse(
        organization_id=org_id,
        corpus_id=corpus_id,
        filename=file.filename,
        chunk_count=res["chunk_count"],
        status="ready",
        message=f"Document '{file.filename}' successfully ingested into private corpus ({res['chunk_count']} chunks indexed).",
    )


@router.get(
    "/api/v1/corpora",
    response_model=list[CorpusItemResponse],
    summary="List private corpora for authenticated tenant",
    tags=["Custom Corpora"],
)
async def list_tenant_corpora(
    api_key_info: ApiKeyInfo = Depends(verify_api_key),
) -> list[CorpusItemResponse]:
    """List all available private and standard evidence corpora for the tenant."""
    return [
        CorpusItemResponse(
            id="corpus_nice_ng136",
            name="NICE NG136 (Hypertension in Adults)",
            domain="hypertension",
            document_count=1,
            chunk_count=23,
            status="ready",
            created_at="2026-08-01T00:00:00Z",
        ),
        CorpusItemResponse(
            id="corpus_who_2021",
            name="WHO Pharmacological Treatment of Hypertension",
            domain="hypertension",
            document_count=1,
            chunk_count=12,
            status="ready",
            created_at="2026-08-01T00:00:00Z",
        ),
    ]


# ============================================================
# MULTI-TENANT AUTH & USER MANAGEMENT ENDPOINTS
# ============================================================

# (Auth imports already at top of file)
from backend.database import DatabaseRepository, verify_password
from backend.schemas import (
    AdminStatsResponse,
    AdminUserItem,
    AuthResponse,
    ConversationCreateRequest,
    ConversationItemResponse,
    ConversationUpdateRequest,
    MessageCreateRequest,
    MessageItemResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)


@router.post(
    "/api/v1/auth/register",
    response_model=AuthResponse,
    summary="Register new clinician or administrator account",
    tags=["Authentication"],
)
async def register_user(req: UserRegisterRequest) -> AuthResponse:
    existing = DatabaseRepository.get_user_by_email(req.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMAIL_EXISTS", "message": "An account with this email already exists."},
        )

    user_dict = DatabaseRepository.create_user(
        email=req.email,
        password=req.password,
        full_name=req.full_name,
        organization_name=req.organization_name,
        role=req.role,
    )

    token = create_jwt_token({
        "sub": user_dict["id"],
        "user_id": user_dict["id"],
        "email": user_dict["email"],
        "role": user_dict["role"],
        "org_id": user_dict["organization_id"],
    })

    return AuthResponse(
        access_token=token,
        token_type="bearer",
        user=UserProfileResponse(
            id=user_dict["id"],
            email=user_dict["email"],
            full_name=user_dict["full_name"],
            role=user_dict["role"],
            organization_id=user_dict["organization_id"],
            organization_name=user_dict.get("organization_name", "Clinical Medical Center"),
        ),
    )


@router.post(
    "/api/v1/auth/login",
    response_model=AuthResponse,
    summary="Authenticate with email and password",
    tags=["Authentication"],
)
async def login_user(req: UserLoginRequest) -> AuthResponse:
    user = DatabaseRepository.get_user_by_email(req.email)
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )

    if not user.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_DISABLED", "message": "Account has been deactivated. Contact administrator."},
        )

    token = create_jwt_token({
        "sub": user["id"],
        "user_id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "org_id": user["organization_id"],
    })

    return AuthResponse(
        access_token=token,
        token_type="bearer",
        user=UserProfileResponse(
            id=user["id"],
            email=user["email"],
            full_name=user["full_name"],
            role=user["role"],
            organization_id=user["organization_id"],
            organization_name=user.get("organization_name", "Clinical Medical Center"),
        ),
    )


@router.get(
    "/api/v1/auth/me",
    response_model=UserProfileResponse,
    summary="Get currently authenticated user profile",
    tags=["Authentication"],
)
async def get_my_profile(current_user: dict[str, Any] = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        role=current_user["role"],
        organization_id=current_user["organization_id"],
        organization_name=current_user.get("organization_name", "Clinical Medical Center"),
    )


@router.get(
    "/api/v1/auth/user-key",
    summary="Get user personalized API key and live daily quota consumption",
    tags=["Authentication"],
)
async def get_user_api_key_endpoint(
    current_user: Optional[dict[str, Any]] = Depends(get_current_user_optional),
) -> dict[str, Any]:
    if not current_user:
        return {
            "key": "med_demo_live_2026",
            "owner_name": "Clinical Demo User",
            "organization": "Public Healthcare Evaluation",
            "tier": "clinical_pro",
            "daily_quota": 1000,
            "queries_used_today": 0,
            "remaining_quota": 1000,
            "total_queries": 0,
            "avg_latency_ms": 38.5,
            "endpoint": "http://localhost:8000/api/v1/query",
            "docs_url": "http://localhost:8000/docs",
        }

    user_email = current_user["email"]
    user_id = current_user["id"]
    org_id = current_user.get("organization_id", "org_default_nhs")
    full_name = current_user.get("full_name", "Authenticated Clinician")
    org_name = current_user.get("organization_name", "Clinical Medical Practice")
    role = current_user.get("role", "clinician")

    stats = DatabaseRepository.get_user_usage_stats(user_email)
    key_record = DatabaseRepository.get_or_create_user_api_key(user_id, org_id, full_name)

    daily_quota = 1000
    queries_today = stats.get("queries_today", 0)
    remaining_quota = max(0, daily_quota - queries_today)
    raw_key = key_record.get("key_hash") or f"med_live_{user_id[:8]}"

    if raw_key not in API_KEYS_STORE:
        API_KEYS_STORE[raw_key] = ApiKeyInfo(
            key=raw_key,
            owner_name=full_name,
            organization=org_name,
            tier=SubscriptionTier.CLINICAL_PRO,
            daily_quota=daily_quota,
            created_at=datetime.now(timezone.utc).isoformat(),
            last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            queries_used_today=queries_today,
            total_queries=stats.get("queries_total", 0),
        )

    return {
        "key": raw_key,
        "owner_name": full_name,
        "organization": org_name,
        "tier": "clinical_pro",
        "daily_quota": daily_quota,
        "queries_used_today": queries_today,
        "remaining_quota": remaining_quota,
        "total_queries": stats.get("queries_total", 0),
        "avg_latency_ms": stats.get("avg_latency_ms", 38.5),
        "endpoint": "http://localhost:8000/api/v1/query",
        "docs_url": "http://localhost:8000/docs",
    }


@router.post(
    "/api/v1/auth/user-key/regenerate",
    summary="Regenerate a fresh personalized API key for the authenticated user",
    tags=["Authentication"],
)
async def regenerate_user_api_key_endpoint(
    current_user: Optional[dict[str, Any]] = Depends(get_current_user_optional),
) -> dict[str, Any]:
    if not current_user:
        import uuid
        new_key = f"med_live_demo_{uuid.uuid4().hex[:12]}"
        return {
            "key": new_key,
            "owner_name": "Clinical Demo User",
            "organization": "Public Healthcare Evaluation",
            "tier": "clinical_pro",
            "daily_quota": 1000,
            "queries_used_today": 0,
            "remaining_quota": 1000,
            "total_queries": 0,
            "avg_latency_ms": 0.0,
            "endpoint": "http://localhost:8000/api/v1/query",
            "docs_url": "http://localhost:8000/docs",
        }

    user_email = current_user["email"]
    user_id = current_user["id"]
    org_id = current_user.get("organization_id", "org_default_nhs")
    full_name = current_user.get("full_name", "Authenticated Clinician")
    org_name = current_user.get("organization_name", "Clinical Medical Practice")

    stats = DatabaseRepository.get_user_usage_stats(user_email)
    new_key_record = DatabaseRepository.regenerate_user_api_key(user_id, org_id, full_name)
    raw_key = new_key_record.get("key_hash")

    API_KEYS_STORE[raw_key] = ApiKeyInfo(
        key=raw_key,
        owner_name=full_name,
        organization=org_name,
        tier=SubscriptionTier.CLINICAL_PRO,
        daily_quota=1000,
        created_at=datetime.now(timezone.utc).isoformat(),
        last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        queries_used_today=stats.get("queries_today", 0),
        total_queries=stats.get("queries_total", 0),
    )

    return {
        "key": raw_key,
        "owner_name": full_name,
        "organization": org_name,
        "tier": "clinical_pro",
        "daily_quota": 1000,
        "queries_used_today": stats.get("queries_today", 0),
        "remaining_quota": max(0, 1000 - stats.get("queries_today", 0)),
        "total_queries": stats.get("queries_total", 0),
        "avg_latency_ms": stats.get("avg_latency_ms", 38.5),
        "endpoint": "http://localhost:8000/api/v1/query",
        "docs_url": "http://localhost:8000/docs",
    }


# ============================================================
# ADMIN RBAC & ANALYTICS DASHBOARD ENDPOINTS
# ============================================================

@router.get(
    "/api/v1/admin/stats",
    response_model=AdminStatsResponse,
    summary="Get system-wide clinical AI operational statistics (Admin only)",
    tags=["Admin"],
)
async def get_admin_dashboard_stats(
    admin_user: dict[str, Any] = Depends(get_current_admin),
) -> AdminStatsResponse:
    stats = DatabaseRepository.get_admin_stats()
    return AdminStatsResponse(**stats)


@router.get(
    "/api/v1/admin/users",
    response_model=list[AdminUserItem],
    summary="List all registered healthcare professionals (Admin only)",
    tags=["Admin"],
)
async def list_admin_users(
    admin_user: dict[str, Any] = Depends(get_current_admin),
) -> list[AdminUserItem]:
    users = DatabaseRepository.list_all_users()
    return [
        AdminUserItem(
            id=u["id"],
            email=u["email"],
            full_name=u["full_name"],
            role=u["role"],
            is_active=bool(u.get("is_active", 1)),
            created_at=u["created_at"],
            organization_name=u.get("organization_name"),
            conversation_count=u.get("conversation_count", 0),
        )
        for u in users
    ]


@router.get(
    "/api/v1/admin/audit-logs",
    summary="Stream real-time query audit logs (Admin only)",
    tags=["Admin"],
)
async def list_admin_audit_logs(
    limit: int = 50,
    admin_user: dict[str, Any] = Depends(get_current_admin),
) -> list[dict[str, Any]]:
    return DatabaseRepository.list_audit_logs(limit=limit)


# ============================================================
# PERSISTED USER CONVERSATIONS ENDPOINTS
# ============================================================

@router.get(
    "/api/v1/conversations",
    response_model=list[ConversationItemResponse],
    summary="List all chat threads for the logged-in user",
    tags=["Conversations"],
)
async def list_user_conversations(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[ConversationItemResponse]:
    threads = DatabaseRepository.list_conversations_for_user(current_user["id"])
    return [
        ConversationItemResponse(
            id=t["id"],
            title=t["title"],
            patient_mrn=t.get("patient_mrn"),
            patient_name=t.get("patient_name"),
            user_id=t.get("user_id"),
            organization_id=t.get("organization_id"),
            created_at=t.get("created_at"),
            updated_at=t.get("updated_at"),
            message_count=t.get("message_count", 0),
        )
        for t in threads
    ]


@router.post(
    "/api/v1/conversations",
    response_model=ConversationItemResponse,
    summary="Create a new conversation thread in database",
    tags=["Conversations"],
)
async def create_user_conversation(
    req: ConversationCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> ConversationItemResponse:
    thread = DatabaseRepository.create_conversation(
        user_id=current_user["id"],
        org_id=current_user["organization_id"],
        title=req.title,
        patient_mrn=req.patient_mrn,
        patient_name=req.patient_name,
    )
    return ConversationItemResponse(**thread)


@router.patch(
    "/api/v1/conversations/{conv_id}",
    summary="Update conversation title",
    tags=["Conversations"],
)
async def update_user_conversation(
    conv_id: str,
    req: ConversationUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    updated = DatabaseRepository.update_conversation_title(
        conv_id=conv_id,
        user_id=current_user["id"],
        new_title=req.title.strip()
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or unauthorized"
        )
    return {"status": "ok", "conversation_id": conv_id, "title": req.title.strip()}


@router.delete(
    "/api/v1/conversations/{conv_id}",
    summary="Delete a conversation thread",
    tags=["Conversations"],
)
async def delete_user_conversation(
    conv_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    deleted = DatabaseRepository.delete_conversation(conv_id, current_user["id"])
    return {"status": "ok", "deleted": deleted, "conversation_id": conv_id}


@router.get(
    "/api/v1/conversations/{conv_id}/messages",
    response_model=list[MessageItemResponse],
    summary="Get all messages for a specific conversation",
    tags=["Conversations"],
)
async def get_conversation_messages(
    conv_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[MessageItemResponse]:
    msgs = DatabaseRepository.get_messages_for_conversation(conv_id)
    return [
        MessageItemResponse(
            id=m["id"],
            conversation_id=m["conversation_id"],
            role=m["role"],
            content=m["content"],
            status=m.get("status", "answered"),
            confidence_level=m.get("confidence_level"),
            claims_json=m.get("claims_json"),
            citations_json=m.get("citations_json"),
            latency_ms=m.get("latency_ms", 0.0),
            created_at=m.get("created_at"),
        )
        for m in msgs
    ]


@router.post(
    "/api/v1/conversations/{conv_id}/messages",
    response_model=MessageItemResponse,
    summary="Persist a new message into conversation",
    tags=["Conversations"],
)
async def save_conversation_message(
    conv_id: str,
    req: MessageCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> MessageItemResponse:
    msg = DatabaseRepository.save_message(
        conversation_id=conv_id,
        role=req.role,
        content=req.content,
        status=req.status,
        confidence_level=req.confidence_level,
        claims_json=req.claims_json,
        citations_json=req.citations_json,
        latency_ms=req.latency_ms,
    )
    return MessageItemResponse(
        id=msg["id"],
        conversation_id=conv_id,
        role=req.role,
        content=req.content,
        status=req.status,
        confidence_level=req.confidence_level,
        claims_json=req.claims_json,
        citations_json=req.citations_json,
        latency_ms=req.latency_ms,
    )


