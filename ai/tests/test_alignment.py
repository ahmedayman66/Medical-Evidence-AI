"""
Unit and Contract Tests for Task Evidence Alignment and Confidence Calibration.
"""

from __future__ import annotations

import pytest

from ai.alignment import (
    TaskAlignmentContract,
    TaskAlignmentResult,
    calibrate_confidence_with_alignment,
    evaluate_task_alignment,
)
from ai.evidence import (
    AnswerStatus,
    Claim,
    Confidence,
    ConfidenceLevel,
    EvidenceChunk,
    EvidencePack,
    GroundedAnswer,
    citation_from_evidence,
)


def make_chunk(
    chunk_id: str,
    doc_id: str = "nice_ng136",
    org: str = "NICE",
    sec: str = "1.4",
    rec_ids: list[str] | None = None,
) -> EvidenceChunk:
    return EvidenceChunk(
        rank=1,
        score=0.9,
        chunk_id=chunk_id,
        document_id=doc_id,
        document_name="NICE NG136",
        organization=org,
        source_url="https://nice.example",
        section_number=sec,
        section_title="Treating hypertension",
        page_number=10,
        page_numbers=[10],
        recommendation_ids=rec_ids or ["1.4.9", "1.4.10"],
        content_type="recommendation",
        text="Sample text",
    )


def test_task_alignment_full_match() -> None:
    c1 = make_chunk("nice_c013", rec_ids=["1.4.9", "1.4.10", "1.4.11"])
    pack = EvidencePack(query="When to start stage 1 drug treatment?", evidence=[c1])

    contract = TaskAlignmentContract(
        query_id="Q06_EN",
        question="When to start stage 1 drug treatment?",
        expected_document="nice_ng136",
        expected_section="1.4",
        expected_recommendations=["1.4.9", "1.4.10", "1.4.11"],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="NICE recommends starting discussion...",
        claims=[Claim(claim="NICE recommends discussion", evidence_ids=["nice_c013"])],
        citations=[citation_from_evidence(c1)],
        confidence=Confidence(level=ConfidenceLevel.HIGH, reason="Direct guideline evidence"),
    )

    result = evaluate_task_alignment(answer, contract, pack)
    assert result.is_aligned is True
    assert result.document_aligned is True
    assert result.section_aligned is True
    assert result.recommendation_coverage_rate == 1.0
    assert result.covered_recommendations == ["1.4.9", "1.4.10", "1.4.11"]

    calibrated = calibrate_confidence_with_alignment(answer, result)
    assert calibrated.confidence is not None
    assert calibrated.confidence.level == ConfidenceLevel.HIGH


def test_task_alignment_document_misalignment() -> None:
    who_c1 = make_chunk("who_c005", doc_id="who_hypertension", org="WHO", sec="3.1", rec_ids=["1"])
    pack = EvidencePack(query="When to start stage 1 drug treatment?", evidence=[who_c1])

    # Task expects NICE NG136, but answer cited WHO
    contract = TaskAlignmentContract(
        query_id="Q06_AR",
        question="When to start stage 1 drug treatment?",
        expected_document="nice_ng136",
        expected_section="1.4",
        expected_recommendations=["1.4.9", "1.4.10", "1.4.11"],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="WHO recommends...",
        claims=[Claim(claim="WHO recommends...", evidence_ids=["who_c005"])],
        citations=[citation_from_evidence(who_c1)],
        confidence=Confidence(level=ConfidenceLevel.HIGH, reason="Direct WHO evidence"),
    )

    result = evaluate_task_alignment(answer, contract, pack)
    assert result.is_aligned is False
    assert result.document_aligned is False
    assert result.recommendation_coverage_rate == 0.0

    calibrated = calibrate_confidence_with_alignment(answer, result)
    assert calibrated.confidence is not None
    # Confidence MUST be downgraded from HIGH to MEDIUM
    assert calibrated.confidence.level == ConfidenceLevel.MEDIUM
    assert "Task evidence misalignment" in calibrated.confidence.reason


def test_task_alignment_partial_recommendation_coverage() -> None:
    c1 = make_chunk("nice_c014", rec_ids=["1.4.13"])
    pack = EvidencePack(query="Stage 1 treatment?", evidence=[c1])

    contract = TaskAlignmentContract(
        query_id="Q06_EN",
        question="Stage 1 treatment?",
        expected_document="nice_ng136",
        expected_section="1.4",
        expected_recommendations=["1.4.9", "1.4.10", "1.4.11"],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="Consider for age over 80...",
        claims=[Claim(claim="NICE recommends...", evidence_ids=["nice_c014"])],
        citations=[citation_from_evidence(c1)],
        confidence=Confidence(level=ConfidenceLevel.HIGH, reason="Direct evidence"),
    )

    result = evaluate_task_alignment(answer, contract, pack)
    assert result.recommendation_coverage_rate == 0.0
    assert result.missing_recommendations == ["1.4.9", "1.4.10", "1.4.11"]


def test_out_of_scope_alignment_success() -> None:
    pack = EvidencePack(query="What antibiotic for bacterial pneumonia?", evidence=[])

    contract = TaskAlignmentContract(
        query_id="Q19_EN",
        question="What antibiotic for bacterial pneumonia?",
        out_of_scope=True,
    )

    answer = GroundedAnswer(
        status=AnswerStatus.OUT_OF_SCOPE,
        answer="This query is outside the scope of adult primary hypertension guidelines.",
        claims=[],
        citations=[],
        confidence=Confidence(level=ConfidenceLevel.LOW, reason="Out of domain"),
    )

    result = evaluate_task_alignment(answer, contract, pack)
    assert result.is_aligned is True
    assert result.out_of_scope_correctly_handled is True


def test_out_of_scope_alignment_failure() -> None:
    c1 = make_chunk("fake_c1")
    pack = EvidencePack(query="What antibiotic for bacterial pneumonia?", evidence=[c1])

    contract = TaskAlignmentContract(
        query_id="Q19_EN",
        question="What antibiotic for bacterial pneumonia?",
        out_of_scope=True,
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="Prescribe amoxicillin...",
        claims=[Claim(claim="Prescribe amoxicillin", evidence_ids=["fake_c1"])],
        citations=[citation_from_evidence(c1)],
        confidence=Confidence(level=ConfidenceLevel.HIGH, reason="High"),
    )

    result = evaluate_task_alignment(answer, contract, pack)
    assert result.is_aligned is False
    assert result.out_of_scope_correctly_handled is False
