"""
Day 3 Grounding and Claim Validation Layer.

Ensures that LLM-generated answers and claims are strictly traceable,
medically grounded in retrieved EvidencePack chunks, attribute sources
accurately (NICE vs WHO), prefer direct recommendation chunks over
supporting/rationale chunks, and have citations derived exclusively
by the backend from EvidenceChunk metadata.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from ai.evidence import (
    Claim,
    Citation,
    EvidenceChunk,
    EvidencePack,
    citation_from_evidence,
)

logger = logging.getLogger(__name__)


class GroundingValidationError(ValueError):
    """Raised when a generated claim violates grounding or traceability rules."""
    pass


@dataclass
class GroundingDiagnostics:
    """Diagnostic metrics and evaluation results for generated claims."""

    is_valid: bool
    total_claims: int = 0
    grounded_claims: int = 0
    grounding_rate: float = 1.0
    citation_validity_rate: float = 1.0
    primary_recommendation_usage_rate: float = 1.0
    invalid_evidence_reference_count: int = 0
    source_attribution_errors: int = 0
    supporting_only_claims: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize diagnostics to dictionary."""
        return {
            "is_valid": self.is_valid,
            "total_claims": self.total_claims,
            "grounded_claims": self.grounded_claims,
            "grounding_rate": round(self.grounding_rate, 4),
            "citation_validity_rate": round(self.citation_validity_rate, 4),
            "primary_recommendation_usage_rate": round(
                self.primary_recommendation_usage_rate, 4
            ),
            "invalid_evidence_reference_count": self.invalid_evidence_reference_count,
            "source_attribution_errors": self.source_attribution_errors,
            "supporting_only_claims": self.supporting_only_claims,
            "errors": self.errors,
            "warnings": self.warnings,
        }


# Keywords used to identify recommendation intent in claims
_RECOMMENDATION_KEYWORDS_EN = (
    "recommend",
    "recommends",
    "recommendation",
    "advise",
    "advises",
    "suggest",
    "suggests",
    "guideline",
    "should",
    "must",
    "offer",
    "offers",
    "treat",
    "treatment",
    "initiate",
    "initiating",
    "starting",
    "threshold",
    "target",
    "prescribe",
    "consider",
    "discuss",
)

_RECOMMENDATION_KEYWORDS_AR = (
    "توصي",
    "يوصي",
    "توصية",
    "توجيه",
    "توجيهات",
    "إرشاد",
    "إرشادات",
    "ينبغي",
    "يجب",
    "بدء",
    "علاج",
    "الأدوية",
    "الدوائي",
    "المرحلة الأولى",
    "مناقشة",
    "تقديم",
    "الهدف",
    "عتبة",
)

_NICE_PATTERNS = [
    re.compile(r"\bnice\b", re.IGNORECASE),
    re.compile(r"national institute for health and care excellence", re.IGNORECASE),
    re.compile(r"نايس"),
    re.compile(r"المعهد الوطني"),
]

_WHO_PATTERNS = [
    re.compile(r"\bwho\b", re.IGNORECASE),
    re.compile(r"world health organization", re.IGNORECASE),
    re.compile(r"منظمة الصحة العالمية"),
    re.compile(r"الصحة العالمية"),
]


def _mentions_nice(text: str) -> bool:
    """Check if text refers to NICE guidelines."""
    return any(p.search(text) for p in _NICE_PATTERNS)


def _mentions_who(text: str) -> bool:
    """Check if text refers to WHO guidelines."""
    return any(p.search(text) for p in _WHO_PATTERNS)


def _is_recommendation_claim(claim_text: str) -> bool:
    """Check if claim asserts or describes a guideline recommendation."""
    text_lower = claim_text.lower()
    if any(kw in text_lower for kw in _RECOMMENDATION_KEYWORDS_EN):
        return True
    if any(kw in claim_text for kw in _RECOMMENDATION_KEYWORDS_AR):
        return True
    return False


def validate_evidence_reference(
    claim: Claim,
    evidence_pack: EvidencePack,
) -> None:
    """
    Validate that claim has non-empty text and references valid retrieved chunk IDs.
    
    Rules:
    - RULE A: Every claim must have non-empty text and at least one evidence ID.
    - RULE B: Every evidence ID must exist in the current EvidencePack.
    - RULE C: No citation of unretrieved chunks.
    """
    if not claim.claim or not claim.claim.strip():
        raise GroundingValidationError("Claim text cannot be empty.")

    if not claim.evidence_ids:
        raise GroundingValidationError(
            f"Claim has no evidence IDs: {claim.claim!r}"
        )

    valid_ids = evidence_pack.evidence_ids()
    invalid_ids = set(claim.evidence_ids) - valid_ids

    if invalid_ids:
        raise GroundingValidationError(
            f"Claim references evidence that was not retrieved: {sorted(invalid_ids)}"
        )


def validate_source_attribution(
    claim: Claim,
    evidence_pack: EvidencePack,
) -> None:
    """
    Validate that guideline attribution in claim text matches evidence metadata.
    
    Rule:
    - RULE F: WHO claims must cite WHO evidence, NICE claims must cite NICE evidence.
      Never allow cross-attribution.
    """
    has_nice = _mentions_nice(claim.claim)
    has_who = _mentions_who(claim.claim)

    if has_nice and not has_who:
        # Must only cite NICE chunks
        for cid in claim.evidence_ids:
            chunk = evidence_pack.get(cid)
            if chunk is not None and chunk.organization.upper() != "NICE":
                raise GroundingValidationError(
                    f"Source attribution error: Claim mentions NICE but cites "
                    f"{chunk.organization} evidence ({cid}): {claim.claim!r}"
                )
    elif has_who and not has_nice:
        # Must only cite WHO chunks
        for cid in claim.evidence_ids:
            chunk = evidence_pack.get(cid)
            if chunk is not None and chunk.organization.upper() != "WHO":
                raise GroundingValidationError(
                    f"Source attribution error: Claim mentions WHO but cites "
                    f"{chunk.organization} evidence ({cid}): {claim.claim!r}"
                )


def detect_supporting_only_recommendation_claim(
    claim: Claim,
    evidence_pack: EvidencePack,
) -> bool:
    """
    Detect if a recommendation claim cites ONLY supporting/rationale chunks
    (for any organization referenced) when direct recommendation chunks exist
    in the EvidencePack for that organization.
    """
    cited_chunks: list[EvidenceChunk] = []
    for cid in claim.evidence_ids:
        chunk = evidence_pack.get(cid)
        if chunk is not None:
            cited_chunks.append(chunk)

    if not cited_chunks:
        return False

    # Check if claim asserts a recommendation
    if not _is_recommendation_claim(claim.claim):
        return False

    # Group cited chunks by organization
    org_to_cited: dict[str, list[EvidenceChunk]] = {}
    for chunk in cited_chunks:
        org_to_cited.setdefault(chunk.organization.upper(), []).append(chunk)

    # For each organization present in cited chunks, check if all chunks are non-recommendation
    # while the pack contains recommendation chunks for that organization
    for org, chunks in org_to_cited.items():
        if all(c.content_type != "recommendation" for c in chunks):
            # Check if pack has recommendation chunks for this org
            has_rec_in_pack = any(
                pc.organization.upper() == org and pc.content_type == "recommendation"
                for pc in evidence_pack.evidence
            )
            if has_rec_in_pack:
                return True

    return False


def validate_recommendation_support(
    claim: Claim,
    evidence_pack: EvidencePack,
) -> None:
    """
    Validate that recommendation claims use direct recommendation evidence.
    
    Rules:
    - RULE D: Prefer recommendation evidence over supporting evidence.
    - RULE E: If direct recommendation evidence exists in the pack, citing
      ONLY supporting evidence is invalid.
    """
    if detect_supporting_only_recommendation_claim(claim, evidence_pack):
        cited_orgs = {
            evidence_pack.get(cid).organization.upper()  # type: ignore[union-attr]
            for cid in claim.evidence_ids
            if evidence_pack.get(cid) is not None
        }
        available_rec_ids = [
            c.chunk_id
            for c in evidence_pack.evidence
            if c.organization.upper() in cited_orgs and c.content_type == "recommendation"
        ]
        raise GroundingValidationError(
            f"Primary recommendation violation: Claim asserts a recommendation but cites "
            f"only supporting evidence {claim.evidence_ids}. Direct recommendation chunks "
            f"{available_rec_ids} must be cited."
        )


def validate_claim_evidence_contract(
    claims: list[Claim],
    evidence_pack: EvidencePack,
) -> None:
    """Validate all claims against the grounding rules."""
    validate_generated_claims(claims, evidence_pack, raise_on_error=True)


def validate_generated_claims(
    claims: list[Claim],
    evidence_pack: EvidencePack,
    raise_on_error: bool = False,
) -> GroundingDiagnostics:
    """
    Perform comprehensive grounding validation across all generated claims.
    
    Checks:
    1. Structural validity (IDs exist in pack, non-empty text)
    2. Source attribution consistency (NICE vs WHO)
    3. Primary recommendation evidence preference
    
    Returns GroundingDiagnostics with computed rates and details.
    """
    if not claims:
        return GroundingDiagnostics(
            is_valid=True,
            total_claims=0,
            grounded_claims=0,
            grounding_rate=1.0,
            citation_validity_rate=1.0,
            primary_recommendation_usage_rate=1.0,
        )

    errors: list[str] = []
    warnings: list[str] = []
    invalid_refs = 0
    source_errors = 0
    supporting_only_count = 0
    recommendation_claim_count = 0
    valid_recommendation_claim_count = 0
    grounded_claim_count = 0

    for claim in claims:
        claim_has_error = False

        # 1. Evidence reference check
        try:
            validate_evidence_reference(claim, evidence_pack)
        except GroundingValidationError as exc:
            errors.append(str(exc))
            invalid_refs += 1
            claim_has_error = True
            if raise_on_error:
                raise

        # 2. Source attribution check
        try:
            validate_source_attribution(claim, evidence_pack)
        except GroundingValidationError as exc:
            errors.append(str(exc))
            source_errors += 1
            claim_has_error = True
            if raise_on_error:
                raise

        # 3. Recommendation support check
        is_rec = _is_recommendation_claim(claim.claim)
        if is_rec:
            recommendation_claim_count += 1
            is_supporting_only = detect_supporting_only_recommendation_claim(
                claim, evidence_pack
            )
            if is_supporting_only:
                supporting_only_count += 1
                claim_has_error = True
                msg = (
                    f"Recommendation claim '{claim.claim[:60]}...' cites only "
                    f"supporting evidence {claim.evidence_ids} when direct "
                    f"recommendation chunks exist."
                )
                errors.append(msg)
                if raise_on_error:
                    validate_recommendation_support(claim, evidence_pack)
            else:
                valid_recommendation_claim_count += 1

        if not claim_has_error:
            grounded_claim_count += 1

    total = len(claims)
    grounding_rate = grounded_claim_count / total if total > 0 else 1.0
    rec_rate = (
        valid_recommendation_claim_count / recommendation_claim_count
        if recommendation_claim_count > 0
        else 1.0
    )
    is_valid = len(errors) == 0

    return GroundingDiagnostics(
        is_valid=is_valid,
        total_claims=total,
        grounded_claims=grounded_claim_count,
        grounding_rate=grounding_rate,
        citation_validity_rate=1.0 if invalid_refs == 0 else max(0.0, 1.0 - (invalid_refs / total)),
        primary_recommendation_usage_rate=rec_rate,
        invalid_evidence_reference_count=invalid_refs,
        source_attribution_errors=source_errors,
        supporting_only_claims=supporting_only_count,
        errors=errors,
        warnings=warnings,
    )


def build_citations_from_claims(
    claims: list[Claim],
    evidence_pack: EvidencePack,
    raise_on_error: bool = True,
) -> list[Citation]:
    """
    Build Citation objects strictly from verified EvidenceChunk metadata.

    RULE G & H: Decouple citation generation completely from LLM generation.
    """
    seen_ids: set[str] = set()
    citations: list[Citation] = []

    for claim in claims:
        for evidence_id in claim.evidence_ids:
            if evidence_id in seen_ids:
                continue
            seen_ids.add(evidence_id)

            evidence = evidence_pack.get(evidence_id)
            if evidence is None:
                if raise_on_error:
                    raise GroundingValidationError(
                        f"Cannot build citation for unknown evidence ID: {evidence_id}"
                    )
                logger.warning("Skipping citation build for unknown evidence ID: %s", evidence_id)
                continue

            citations.append(citation_from_evidence(evidence))

    return citations
