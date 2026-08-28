"""
Comprehensive Unit and Regression Tests for Day 3 Grounding and Traceability Layer.

Tests cover:
1. Unknown evidence ID -> rejected
2. Empty evidence IDs -> rejected
3. Supporting-only recommendation claim -> rejected when primary recommendation exists
4. Direct recommendation evidence -> accepted
5. WHO claim with NICE evidence -> rejected
6. NICE claim with WHO evidence -> rejected
7. Citation metadata is derived strictly from EvidenceChunk
8. Unknown citation metadata cannot be injected
9. Insufficient evidence status is accepted
10. Out-of-scope status is accepted
11. Q06_AR primary evidence preference
12. Q05_EN source separation
"""

from __future__ import annotations

import pytest

from ai.evidence import (
    AnswerStatus,
    Claim,
    Confidence,
    ConfidenceLevel,
    EvidenceChunk,
    EvidencePack,
    GroundedAnswer,
    citation_from_evidence,
    validate_claims,
    validate_citations,
)
from ai.grounding import (
    GroundingValidationError,
    build_citations_from_claims,
    detect_supporting_only_recommendation_claim,
    validate_evidence_reference,
    validate_generated_claims,
    validate_recommendation_support,
    validate_source_attribution,
)


def make_chunk(
    chunk_id: str,
    org: str = "NICE",
    doc_id: str = "nice_ng136",
    doc_name: str = "NICE NG136",
    sec_num: str = "1.4",
    content_type: str = "recommendation",
    rec_ids: list[str] | None = None,
    text: str = "Evidence text",
) -> EvidenceChunk:
    return EvidenceChunk(
        rank=1,
        score=0.95,
        chunk_id=chunk_id,
        document_id=doc_id,
        document_name=doc_name,
        organization=org,
        source_url=f"https://guidelines.example/{org.lower()}",
        section_number=sec_num,
        section_title="Treatment Section",
        page_number=10,
        page_numbers=[10, 11],
        recommendation_ids=rec_ids or ["1.4.10"],
        content_type=content_type,
        text=text,
    )


# 1. Unknown evidence ID -> rejected
def test_unknown_evidence_id_rejected() -> None:
    rec_chunk = make_chunk("nice_ng136_1.4_c013")
    pack = EvidencePack(query="Test query", evidence=[rec_chunk])

    claim = Claim(claim="NICE recommends treatment", evidence_ids=["fake_chunk_999"])
    with pytest.raises(GroundingValidationError, match="references evidence that was not retrieved"):
        validate_evidence_reference(claim, pack)


# 2. Empty evidence IDs -> rejected
def test_empty_evidence_ids_rejected() -> None:
    rec_chunk = make_chunk("nice_ng136_1.4_c013")
    pack = EvidencePack(query="Test query", evidence=[rec_chunk])

    claim = Claim(claim="NICE recommends treatment", evidence_ids=[])
    with pytest.raises(GroundingValidationError, match="has no evidence IDs"):
        validate_evidence_reference(claim, pack)

    empty_text_claim = Claim(claim="   ", evidence_ids=["nice_ng136_1.4_c013"])
    with pytest.raises(GroundingValidationError, match="text cannot be empty"):
        validate_evidence_reference(empty_text_claim, pack)


# 3. Supporting-only recommendation claim -> rejected when primary exists
def test_supporting_only_recommendation_claim_rejected_when_primary_exists() -> None:
    primary_chunk = make_chunk(
        "nice_ng136_1.4_c013",
        org="NICE",
        content_type="recommendation",
        rec_ids=["1.4.10"],
    )
    supporting_chunk = make_chunk(
        "nice_ng136_special_c003",
        org="NICE",
        content_type="supporting",
        rec_ids=[],
    )
    pack = EvidencePack(query="Test query", evidence=[primary_chunk, supporting_chunk])

    bad_claim = Claim(
        claim="NICE recommends discussing antihypertensive treatment for stage 1 hypertension",
        evidence_ids=["nice_ng136_special_c003"],
    )

    assert detect_supporting_only_recommendation_claim(bad_claim, pack) is True

    with pytest.raises(GroundingValidationError, match="Primary recommendation violation"):
        validate_recommendation_support(bad_claim, pack)


# 4. Direct recommendation evidence -> accepted
def test_direct_recommendation_evidence_accepted() -> None:
    primary_chunk = make_chunk(
        "nice_ng136_1.4_c013",
        org="NICE",
        content_type="recommendation",
        rec_ids=["1.4.10", "1.4.11"],
    )
    pack = EvidencePack(query="Test query", evidence=[primary_chunk])

    good_claim = Claim(
        claim="NICE recommends discussing starting antihypertensive drug treatment with adults under 80 with stage 1 hypertension and target organ damage or CVD risk >= 10%",
        evidence_ids=["nice_ng136_1.4_c013"],
    )

    diag = validate_generated_claims([good_claim], pack, raise_on_error=True)
    assert diag.is_valid is True
    assert diag.grounding_rate == 1.0
    assert diag.primary_recommendation_usage_rate == 1.0


# 5. WHO claim with NICE evidence -> rejected
def test_who_claim_with_nice_evidence_rejected() -> None:
    nice_chunk = make_chunk("nice_ng136_1.4_c013", org="NICE")
    pack = EvidencePack(query="Test query", evidence=[nice_chunk])

    mismatched_claim = Claim(
        claim="WHO recommends initiating treatment at 140/90 mmHg",
        evidence_ids=["nice_ng136_1.4_c013"],
    )

    with pytest.raises(GroundingValidationError, match="Source attribution error"):
        validate_source_attribution(mismatched_claim, pack)


# 6. NICE claim with WHO evidence -> rejected
def test_nice_claim_with_who_evidence_rejected() -> None:
    who_chunk = make_chunk(
        "who_hypertension_3.1_c005",
        org="WHO",
        doc_id="who_hypertension",
        doc_name="WHO Hypertension Guideline",
    )
    pack = EvidencePack(query="Test query", evidence=[who_chunk])

    mismatched_claim = Claim(
        claim="NICE recommends initiating treatment for stage 1 hypertension",
        evidence_ids=["who_hypertension_3.1_c005"],
    )

    with pytest.raises(GroundingValidationError, match="Source attribution error"):
        validate_source_attribution(mismatched_claim, pack)


# 7. Citation metadata is derived from EvidenceChunk
def test_citation_metadata_derived_from_evidence_chunk() -> None:
    chunk = make_chunk(
        "nice_ng136_1.4_c013",
        org="NICE",
        doc_id="nice_ng136",
        doc_name="NICE NG136 Guideline",
        sec_num="1.4",
        rec_ids=["1.4.10", "1.4.11"],
    )
    pack = EvidencePack(query="Test query", evidence=[chunk])

    claims = [
        Claim(
            claim="NICE recommends treatment discussion for stage 1 hypertension",
            evidence_ids=["nice_ng136_1.4_c013"],
        )
    ]

    citations = build_citations_from_claims(claims, pack)
    assert len(citations) == 1
    cit = citations[0]
    assert cit.evidence_id == "nice_ng136_1.4_c013"
    assert cit.organization == "NICE"
    assert cit.document_name == "NICE NG136 Guideline"
    assert cit.section_number == "1.4"
    assert cit.recommendation_ids == ["1.4.10", "1.4.11"]


# 8. Unknown citation metadata cannot be injected
def test_unknown_citation_metadata_cannot_be_injected() -> None:
    chunk = make_chunk("nice_ng136_1.4_c013", org="NICE")
    pack = EvidencePack(query="Test query", evidence=[chunk])

    claims = [
        Claim(
            claim="NICE recommends treatment",
            evidence_ids=["injected_chunk_999"],
        )
    ]

    with pytest.raises(GroundingValidationError, match="Cannot build citation for unknown evidence ID"):
        build_citations_from_claims(claims, pack)


# 9. Insufficient evidence status is accepted
def test_insufficient_evidence_status_accepted() -> None:
    pack = EvidencePack(query="Unknown question", evidence=[])

    answer = GroundedAnswer(
        status=AnswerStatus.INSUFFICIENT_EVIDENCE,
        answer="No relevant evidence available in the retrieved guidelines.",
        claims=[],
        citations=[],
        confidence=Confidence(
            level=ConfidenceLevel.LOW,
            reason="No retrieved evidence chunks to support an answer.",
        ),
        limitation="Evidence pack is empty.",
    )

    validate_claims(answer, pack)
    validate_citations(answer, pack)
    assert answer.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert len(answer.claims) == 0
    assert len(answer.citations) == 0


# 10. Out-of-scope status is accepted
def test_out_of_scope_status_accepted() -> None:
    pack = EvidencePack(query="What is the treatment for malaria?", evidence=[])

    answer = GroundedAnswer(
        status=AnswerStatus.OUT_OF_SCOPE,
        answer="The question is outside the scope of adult primary hypertension guidelines.",
        claims=[],
        citations=[],
        confidence=Confidence(
            level=ConfidenceLevel.LOW,
            reason="Query does not pertain to hypertension.",
        ),
        limitation="Out of guideline domain.",
    )

    validate_claims(answer, pack)
    validate_citations(answer, pack)
    assert answer.status == AnswerStatus.OUT_OF_SCOPE


# 11. Q06_AR primary evidence preference
def test_q06_ar_primary_evidence_preference() -> None:
    c013 = make_chunk(
        "nice_ng136_1.4_c013",
        org="NICE",
        content_type="recommendation",
        rec_ids=["1.4.9", "1.4.10", "1.4.11", "1.4.12", "1.4.13"],
    )
    c003 = make_chunk(
        "nice_ng136_special_c003",
        org="NICE",
        content_type="supporting",
        rec_ids=[],
    )
    who_c005 = make_chunk(
        "who_hypertension_3.1_c005",
        org="WHO",
        content_type="recommendation",
        rec_ids=["1"],
    )

    pack = EvidencePack(
        query="متى ينبغي مناقشة بدء العلاج الدوائي لخفض ضغط الدم لدى البالغين المصابين بارتفاع ضغط الدم من المرحلة الأولى؟",
        evidence=[who_c005, c013, c003],
    )

    # Claim using direct recommendation evidence c013
    valid_arabic_claim = Claim(
        claim="توصي إرشادات نايس بمناقشة بدء العلاج الدوائي للبالغين دون 80 عامًا المصابين بارتفاع ضغط دم من المرحلة الأولى مع وجود تلف الأعضاء أو خطر قلبي >= 10%",
        evidence_ids=["nice_ng136_1.4_c013"],
    )
    diag = validate_generated_claims([valid_arabic_claim], pack, raise_on_error=True)
    assert diag.is_valid is True
    assert diag.primary_recommendation_usage_rate == 1.0

    # Claim using supporting c003 alone must be rejected
    invalid_arabic_claim = Claim(
        claim="توصي إرشادات نايس ببدء العلاج في المرحلة الأولى",
        evidence_ids=["nice_ng136_special_c003"],
    )
    with pytest.raises(GroundingValidationError, match="Primary recommendation violation"):
        validate_generated_claims([invalid_arabic_claim], pack, raise_on_error=True)


# 12. Q05_EN source separation
def test_q05_en_source_separation() -> None:
    who_c007 = make_chunk(
        "who_hypertension_3.3_c007",
        org="WHO",
        doc_id="who_hypertension",
        doc_name="WHO Hypertension Guideline",
        sec_num="3.3",
        content_type="recommendation",
        rec_ids=["3"],
    )
    nice_c011 = make_chunk(
        "nice_ng136_1.2_c011",
        org="NICE",
        doc_id="nice_ng136",
        doc_name="NICE NG136",
        sec_num="1.2",
        content_type="recommendation",
        rec_ids=["1.2.1"],
    )
    nice_c013 = make_chunk(
        "nice_ng136_1.4_c013",
        org="NICE",
        doc_id="nice_ng136",
        doc_name="NICE NG136",
        sec_num="1.4",
        content_type="recommendation",
        rec_ids=["1.4.10"],
    )

    pack = EvidencePack(
        query="What cardiovascular risk assessment should be offered to adults with hypertension?",
        evidence=[who_c007, nice_c011, nice_c013],
    )

    claims = [
        Claim(
            claim="WHO suggests cardiovascular disease risk assessment at or after starting antihypertensive medications if feasible without delaying treatment.",
            evidence_ids=["who_hypertension_3.3_c007"],
        ),
        Claim(
            claim="NICE recommends a formal cardiovascular risk assessment using a risk-assessment tool while waiting for confirmation of hypertension diagnosis.",
            evidence_ids=["nice_ng136_1.2_c011"],
        ),
    ]

    diag = validate_generated_claims(claims, pack, raise_on_error=True)
    assert diag.is_valid is True
    assert diag.source_attribution_errors == 0
    assert diag.grounding_rate == 1.0

    citations = build_citations_from_claims(claims, pack)
    assert len(citations) == 2
    assert {c.organization for c in citations} == {"WHO", "NICE"}
