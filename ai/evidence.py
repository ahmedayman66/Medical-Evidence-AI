"""
Day 4 Frozen Evidence & Grounded Answer Contracts (Version 1.0).

This module defines the stable, frozen data contracts exchanged across
the frozen retrieval pipeline, safety guardrails, and grounded generation layer.

FROZEN CONTRACTS (Day 4 v1.0):
- EvidenceChunk
- EvidencePack
- GroundedAnswer
- Claim
- Citation
- Confidence
- ConfidenceLevel
- AnswerStatus
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

CONTRACT_VERSION = "v1.0"


class AnswerStatus(str, Enum):
    """Semantic outcome of a grounded generation request."""

    ANSWERED = "answered"
    PARTIALLY_SUPPORTED = "partially_supported"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    OUT_OF_SCOPE = "out_of_scope"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    GENERATION_ERROR = "generation_error"


class ConfidenceLevel(str, Enum):
    """Qualitative confidence label derived from evidence quality."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class EvidenceChunk:
    """
    Standardized retrieval result.

    This is the traceability contract for a single evidence item.
    """

    rank: int
    score: float
    chunk_id: str

    document_id: str
    document_name: str
    organization: str
    source_url: str

    section_number: str | None
    section_title: str

    page_number: int | None
    page_numbers: list[int]

    recommendation_ids: list[str]
    content_type: str

    text: str

    dense_score: float | None = None
    reranker_score: float | None = None
    meta_boost: float | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize the evidence item to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class EvidencePack:
    """
    Stable input contract passed from retrieval to generation.

    The LLM should receive only the query and evidence selected by
    the frozen retrieval pipeline.
    """

    query: str
    evidence: list[EvidenceChunk]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the evidence pack."""
        return {
            "query": self.query,
            "evidence": [
                item.to_dict()
                for item in self.evidence
            ],
        }

    def evidence_ids(self) -> set[str]:
        """Return the set of evidence IDs available to the generator."""
        return {
            item.chunk_id
            for item in self.evidence
        }

    def get(self, evidence_id: str) -> EvidenceChunk | None:
        """Return an evidence item by chunk ID."""
        for item in self.evidence:
            if item.chunk_id == evidence_id:
                return item
        return None


@dataclass(frozen=True)
class Claim:
    """
    A generated clinical claim and the evidence items supporting it.
    """

    claim: str
    evidence_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the claim."""
        return asdict(self)


@dataclass(frozen=True)
class Citation:
    """
    Human-readable citation resolved from an evidence item.

    Citation data is derived from retrieved metadata; it must not be
    invented by the LLM.
    """

    evidence_id: str
    document_name: str
    organization: str

    section_number: str | None
    section_title: str

    page_numbers: list[int]
    recommendation_ids: list[str]
    content_type: str = "recommendation"

    def to_dict(self) -> dict[str, Any]:
        """Serialize the citation."""
        return asdict(self)


@dataclass(frozen=True)
class Confidence:
    """
    Qualitative confidence label.

    This is intentionally not a probability.
    """

    level: ConfidenceLevel
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize the confidence object."""
        return {
            "level": self.level.value,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class GroundedAnswer:
    """
    Structured output contract for the future generation layer.
    """

    status: AnswerStatus
    answer: str | None

    claims: list[Claim] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)

    confidence: Confidence | None = None
    limitation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize the final grounded answer."""
        return {
            "status": self.status.value,
            "answer": self.answer,
            "claims": [
                claim.to_dict()
                for claim in self.claims
            ],
            "citations": [
                citation.to_dict()
                for citation in self.citations
            ],
            "confidence": (
                self.confidence.to_dict()
                if self.confidence is not None
                else None
            ),
            "limitation": self.limitation,
        }


def citation_from_evidence(
    evidence: EvidenceChunk,
) -> Citation:
    """
    Build a citation from retrieved evidence metadata.

    The citation source is always the evidence object itself.
    """
    return Citation(
        evidence_id=evidence.chunk_id,
        document_name=evidence.document_name,
        organization=evidence.organization,
        section_number=evidence.section_number,
        section_title=evidence.section_title,
        page_numbers=list(evidence.page_numbers),
        recommendation_ids=list(evidence.recommendation_ids),
        content_type=getattr(evidence, "content_type", "recommendation"),
    )


def validate_claims(
    answer: GroundedAnswer,
    evidence_pack: EvidencePack,
) -> None:
    """
    Validate claim -> evidence references structurally and ground them against the EvidencePack.

    Guarantees that cited evidence IDs exist in current retrieval results,
    match source attribution, and prefer direct recommendation evidence.
    """
    from ai.grounding import validate_claim_evidence_contract

    validate_claim_evidence_contract(answer.claims, evidence_pack)


def validate_citations(
    answer: GroundedAnswer,
    evidence_pack: EvidencePack,
) -> None:
    """
    Validate citation IDs against the current evidence pack.

    Citation metadata itself should be generated from evidence objects,
    not freely invented by an LLM.
    """
    valid_ids = evidence_pack.evidence_ids()

    citation_ids = [citation.evidence_id for citation in answer.citations]

    duplicates = {
        evidence_id
        for evidence_id in citation_ids
        if citation_ids.count(evidence_id) > 1
    }

    if duplicates:
        raise ValueError(
            f"Duplicate citation evidence IDs: {sorted(duplicates)}"
        )

    invalid_ids = set(citation_ids) - valid_ids

    if invalid_ids:
        raise ValueError(
            "Citations reference evidence that was not retrieved: "
            f"{sorted(invalid_ids)}"
        )