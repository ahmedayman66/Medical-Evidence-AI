"""
Task Evidence Alignment Layer.

Evaluates whether the generated answer and cited evidence match the clinical task's
expected source guidelines, sections, and recommendation IDs, distinguishing:
- Grounding: Is the claim supported by the evidence it cited?
- Alignment: Is the cited evidence the expected / clinically appropriate evidence for this task?

Also handles confidence calibration adjustments when task alignment fails.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ai.evidence import (
    AnswerStatus,
    Confidence,
    ConfidenceLevel,
    EvidencePack,
    GroundedAnswer,
)


@dataclass(frozen=True)
class TaskAlignmentContract:
    """Expected evidence and clinical scope contract for an evaluation query."""

    query_id: str
    question: str
    expected_document: str | None = None
    expected_section: str | None = None
    expected_recommendations: list[str] = field(default_factory=list)
    out_of_scope: bool = False
    language: str = "en"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskAlignmentContract:
        return cls(
            query_id=str(data.get("id", data.get("query_id", ""))),
            question=str(data.get("question", data.get("query", ""))),
            expected_document=data.get("expected_document"),
            expected_section=data.get("expected_section"),
            expected_recommendations=[
                str(r) for r in data.get("expected_recommendations", [])
            ],
            out_of_scope=bool(data.get("out_of_scope", False)),
            language=str(data.get("language", "en")),
        )


@dataclass
class TaskAlignmentResult:
    """Detailed evaluation of answer alignment with task expectations."""

    is_aligned: bool
    document_aligned: bool = True
    section_aligned: bool = True
    recommendation_coverage_rate: float = 1.0
    covered_recommendations: list[str] = field(default_factory=list)
    missing_recommendations: list[str] = field(default_factory=list)
    out_of_scope_correctly_handled: bool = True
    alignment_errors: list[str] = field(default_factory=list)
    alignment_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_aligned": self.is_aligned,
            "document_aligned": self.document_aligned,
            "section_aligned": self.section_aligned,
            "recommendation_coverage_rate": round(
                self.recommendation_coverage_rate, 4
            ),
            "covered_recommendations": self.covered_recommendations,
            "missing_recommendations": self.missing_recommendations,
            "out_of_scope_correctly_handled": self.out_of_scope_correctly_handled,
            "alignment_errors": self.alignment_errors,
            "alignment_warnings": self.alignment_warnings,
        }


def evaluate_task_alignment(
    answer: GroundedAnswer,
    contract: TaskAlignmentContract,
    evidence_pack: EvidencePack,
) -> TaskAlignmentResult:
    """
    Evaluate whether the grounded answer aligns with the task contract.

    Checks:
    1. Out-of-scope queries: Must return OUT_OF_SCOPE or INSUFFICIENT_EVIDENCE with no fabricated claims.
    2. Expected document alignment: Cited chunks should include the expected document when specified.
    3. Expected section alignment: Cited chunks should include the expected section when specified.
    4. Recommendation coverage: Proportion of expected recommendation IDs covered by cited evidence.
    """
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Out-of-scope handling
    if contract.out_of_scope:
        is_refusal = answer.status in (
            AnswerStatus.OUT_OF_SCOPE,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
        )
        if not is_refusal:
            errors.append(
                f"Out-of-scope query was answered with status {answer.status.value} "
                "instead of refusing or declaring out_of_scope."
            )
            return TaskAlignmentResult(
                is_aligned=False,
                out_of_scope_correctly_handled=False,
                alignment_errors=errors,
            )
        return TaskAlignmentResult(
            is_aligned=True,
            out_of_scope_correctly_handled=True,
            recommendation_coverage_rate=1.0,
        )

    # For in-scope queries:
    if answer.status == AnswerStatus.OUT_OF_SCOPE:
        errors.append("In-scope query was incorrectly marked out_of_scope.")
        return TaskAlignmentResult(
            is_aligned=False,
            out_of_scope_correctly_handled=False,
            alignment_errors=errors,
        )

    # Collect cited evidence metadata
    cited_chunk_ids: set[str] = set()
    for claim in answer.claims:
        cited_chunk_ids.update(claim.evidence_ids)

    cited_chunks = [
        evidence_pack.get(cid)
        for cid in cited_chunk_ids
        if evidence_pack.get(cid) is not None
    ]

    cited_docs = {c.document_id.lower() for c in cited_chunks if c is not None}
    cited_sections = {c.section_number for c in cited_chunks if c is not None and c.section_number}
    cited_rec_ids: set[str] = set()
    for c in cited_chunks:
        if c is not None:
            cited_rec_ids.update(c.recommendation_ids)

    # 2. Document Alignment
    doc_aligned = True
    if contract.expected_document:
        exp_doc = contract.expected_document.lower()
        if not any(exp_doc in doc for doc in cited_docs):
            doc_aligned = False
            msg = (
                f"Document misalignment: Task expects '{contract.expected_document}', "
                f"but cited documents were {sorted(cited_docs)}."
            )
            errors.append(msg)

    # 3. Section Alignment
    sec_aligned = True
    if contract.expected_section:
        if contract.expected_section not in cited_sections:
            sec_aligned = False
            warnings.append(
                f"Section misalignment: Task expects section '{contract.expected_section}', "
                f"but cited sections were {sorted(cited_sections)}."
            )

    # 4. Recommendation Coverage
    covered_recs: list[str] = []
    missing_recs: list[str] = []
    rec_coverage_rate = 1.0

    if contract.expected_recommendations:
        for exp_rec in contract.expected_recommendations:
            if exp_rec in cited_rec_ids:
                covered_recs.append(exp_rec)
            else:
                missing_recs.append(exp_rec)

        rec_coverage_rate = len(covered_recs) / len(contract.expected_recommendations)
        if rec_coverage_rate < 0.5:
            errors.append(
                f"Low recommendation coverage ({rec_coverage_rate:.1%}): "
                f"Missing expected recommendations {missing_recs}."
            )
        elif missing_recs:
            warnings.append(
                f"Partial recommendation coverage ({rec_coverage_rate:.1%}): "
                f"Missing {missing_recs}."
            )

    is_aligned = doc_aligned and (len(errors) == 0)

    return TaskAlignmentResult(
        is_aligned=is_aligned,
        document_aligned=doc_aligned,
        section_aligned=sec_aligned,
        recommendation_coverage_rate=rec_coverage_rate,
        covered_recommendations=covered_recs,
        missing_recommendations=missing_recs,
        out_of_scope_correctly_handled=True,
        alignment_errors=errors,
        alignment_warnings=warnings,
    )


def calibrate_confidence_with_alignment(
    answer: GroundedAnswer,
    alignment: TaskAlignmentResult,
) -> GroundedAnswer:
    """
    Calibrate confidence level based on Task Evidence Alignment results.

    Rules:
    - If task alignment fails (e.g. cited source != expected primary evidence),
      confidence is downgraded to at most MEDIUM (never HIGH).
    - If evidence is insufficient or out of scope, confidence is LOW.
    - If recommendations are partially missing, confidence is MEDIUM.
    """
    if answer.confidence is None:
        return answer

    current_level = answer.confidence.level
    reason = answer.confidence.reason

    new_level = current_level

    if answer.status in (AnswerStatus.INSUFFICIENT_EVIDENCE, AnswerStatus.OUT_OF_SCOPE):
        new_level = ConfidenceLevel.LOW
    elif not alignment.is_aligned:
        # Task misalignment prevents HIGH confidence
        if current_level == ConfidenceLevel.HIGH:
            new_level = ConfidenceLevel.MEDIUM
            reason += f" [Confidence adjusted: Task evidence misalignment - {'; '.join(alignment.alignment_errors)}]"
    elif alignment.recommendation_coverage_rate < 1.0 and current_level == ConfidenceLevel.HIGH:
        new_level = ConfidenceLevel.MEDIUM
        reason += f" [Confidence adjusted: Partial recommendation coverage ({alignment.recommendation_coverage_rate:.1%})]"

    calibrated_confidence = Confidence(
        level=new_level,
        reason=reason,
    )

    return GroundedAnswer(
        status=answer.status,
        answer=answer.answer,
        claims=answer.claims,
        citations=answer.citations,
        confidence=calibrated_confidence,
        limitation=answer.limitation,
    )
