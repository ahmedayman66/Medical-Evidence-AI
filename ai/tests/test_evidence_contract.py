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


def make_evidence(
    chunk_id: str = "nice_ng136_1.3_c012",
) -> EvidenceChunk:
    return EvidenceChunk(
        rank=1,
        score=0.92,
        chunk_id=chunk_id,
        document_id="nice_ng136",
        document_name="NICE NG136",
        organization="NICE",
        source_url="https://example.com/nice",
        section_number="1.3",
        section_title="Cardiovascular risk assessment",
        page_number=12,
        page_numbers=[12, 13],
        recommendation_ids=["1.3.1"],
        content_type="recommendation",
        text="Example evidence text.",
    )


def test_evidence_pack_contains_traceable_ids() -> None:
    evidence = make_evidence()

    pack = EvidencePack(
        query="What assessment is recommended?",
        evidence=[evidence],
    )

    assert pack.evidence_ids() == {
        "nice_ng136_1.3_c012"
    }

    assert pack.get(
        "nice_ng136_1.3_c012"
    ) == evidence


def test_claim_validation_accepts_retrieved_evidence() -> None:
    evidence = make_evidence()

    pack = EvidencePack(
        query="What assessment is recommended?",
        evidence=[evidence],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="The guideline recommends cardiovascular risk assessment.",
        claims=[
            Claim(
                claim=(
                    "The guideline recommends cardiovascular "
                    "risk assessment."
                ),
                evidence_ids=[
                    "nice_ng136_1.3_c012"
                ],
            )
        ],
    )

    validate_claims(answer, pack)


def test_claim_validation_rejects_unknown_evidence() -> None:
    evidence = make_evidence()

    pack = EvidencePack(
        query="What assessment is recommended?",
        evidence=[evidence],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="Unsupported claim.",
        claims=[
            Claim(
                claim="Unsupported claim.",
                evidence_ids=["fake_chunk_id"],
            )
        ],
    )

    with pytest.raises(ValueError):
        validate_claims(answer, pack)


def test_citation_is_derived_from_evidence() -> None:
    evidence = make_evidence()

    citation = citation_from_evidence(evidence)

    assert citation.evidence_id == evidence.chunk_id
    assert citation.document_name == evidence.document_name
    assert citation.section_number == evidence.section_number
    assert citation.page_numbers == evidence.page_numbers
    assert (
        citation.recommendation_ids
        == evidence.recommendation_ids
    )


def test_citation_validation_rejects_unknown_evidence() -> None:
    evidence = make_evidence()

    pack = EvidencePack(
        query="What assessment is recommended?",
        evidence=[evidence],
    )

    answer = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="Example.",
        citations=[
            citation_from_evidence(
                make_evidence("nice_fake_c999")
            )
        ],
        confidence=Confidence(
            level=ConfidenceLevel.HIGH,
            reason="Direct recommendation evidence.",
        ),
    )

    with pytest.raises(ValueError):
        validate_citations(answer, pack)