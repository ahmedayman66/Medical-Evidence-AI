"""
Multi-Guideline Comparative Diff Engine.

Enables side-by-side comparative analysis between NICE NG136 (UK)
and WHO 2021 Hypertension Guidelines:
- Identifies clinical consensus points (shared evidence)
- Highlights clinical divergences (stratification differences, thresholds, combination therapy timing)
- Links verbatim traceable guideline evidence chunks for both guidelines
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class GuidelineComparisonCard:
    """Side-by-side comparative breakdown of a specific clinical topic."""

    topic: str
    topic_description: str
    nice_recommendation: str
    who_recommendation: str
    consensus: list[str]
    differences: list[str]
    nice_chunk_ids: list[str]
    who_chunk_ids: list[str]
    clinical_takeaway: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "topic_description": self.topic_description,
            "nice_recommendation": self.nice_recommendation,
            "who_recommendation": self.who_recommendation,
            "consensus": self.consensus,
            "differences": self.differences,
            "nice_chunk_ids": self.nice_chunk_ids,
            "who_chunk_ids": self.who_chunk_ids,
            "clinical_takeaway": self.clinical_takeaway,
        }


TOPIC_COMPARISONS: dict[str, GuidelineComparisonCard] = {
    "first_line_drugs": GuidelineComparisonCard(
        topic="First-Line Pharmacological Treatment",
        topic_description="Drug selection and stratification for newly diagnosed uncomplicated hypertension.",
        nice_recommendation=(
            "Stratifies Step 1 monotherapy based on age and ethnicity:\n"
            "- Age < 55 and not of Black African/African-Caribbean origin: ACE-inhibitor or ARB (A).\n"
            "- Age >= 55 OR of Black African/African-Caribbean origin: Calcium Channel Blocker (CCB).\n"
            "- Adults with Type 2 Diabetes: ACE-i or ARB regardless of age or ethnicity."
        ),
        who_recommendation=(
            "Recommends any of the three major drug classes as initial monotherapy without ethnic/age stratification:\n"
            "- Thiazide / Thiazide-like diuretic\n"
            "- ACE-inhibitor / ARB\n"
            "- Dihydropyridine Calcium Channel Blocker (DHP-CCB).\n"
            "Emphasizes that long-acting agents should be prioritized."
        ),
        consensus=[
            "Both guidelines agree that ACE-i, ARBs, CCBs, and Thiazide-like diuretics are the core first-line classes.",
            "Both exclude Beta-blockers as routine first-line therapy unless specific compelling indications exist.",
            "Both recommend ACE-i/ARBs as first-line in patients with Type 2 Diabetes.",
        ],
        differences=[
            "NICE mandates strict age (<55 vs >=55) and ethnic stratification for initial Step 1 drug choice.",
            "WHO allows flexible selection among all 3 major classes based on local availability, affordability, and comorbidities.",
        ],
        nice_chunk_ids=["nice_ng136_1.4_c013", "nice_ng136_1.4_c014"],
        who_chunk_ids=["who_hypertension_3.3_c007", "who_hypertension_3.1_c005"],
        clinical_takeaway="In UK practice, follow NICE age/ethnicity rules; in global or resource-limited settings, any of the 3 WHO classes is appropriate.",
    ),
    "combination_therapy": GuidelineComparisonCard(
        topic="Initial Combination Therapy vs Stepped Monotherapy",
        topic_description="When to initiate treatment with two antihypertensive drugs simultaneously.",
        nice_recommendation=(
            "Recommends starting with monotherapy (Step 1), then stepping up to dual combination (Step 2: A+C or A+D), "
            "then triple therapy (Step 3: A+C+D) if blood pressure remains uncontrolled."
        ),
        who_recommendation=(
            "Recommends initiating treatment with dual combination therapy (preferably in a Single-Pill Combination / FDC), "
            "particularly when baseline blood pressure is >= 20/10 mmHg above target or in high CVD risk."
        ),
        consensus=[
            "Both guidelines agree that most patients will ultimately require two or more drugs to achieve target BP.",
            "Both agree that preferred dual combinations are ACE-i/ARB + CCB or ACE-i/ARB + Thiazide-like diuretic.",
        ],
        differences=[
            "NICE follows a sequential stepped-care approach starting with monotherapy for all newly diagnosed patients.",
            "WHO actively encourages upfront initial dual combination therapy (especially Single Pill Combinations) for faster control and better adherence.",
        ],
        nice_chunk_ids=["nice_ng136_1.4_c014", "nice_ng136_1.4_c015"],
        who_chunk_ids=["who_hypertension_3.4_c008"],
        clinical_takeaway="WHO favors upfront fixed-dose combination pills for severe elevations, whereas NICE favors structured sequential titration.",
    ),
    "bp_targets": GuidelineComparisonCard(
        topic="Blood Pressure Treatment Targets",
        topic_description="Target systolic and diastolic blood pressure goals during pharmacological therapy.",
        nice_recommendation=(
            "Clinic BP Targets:\n"
            "- Age < 80 years: < 140/90 mmHg (Daytime ABPM / HBPM < 135/85 mmHg).\n"
            "- Age >= 80 years: < 150/90 mmHg (Daytime ABPM / HBPM < 145/85 mmHg)."
        ),
        who_recommendation=(
            "Clinic BP Targets:\n"
            "- Adults without comorbidities: < 140/90 mmHg.\n"
            "- Adults with established CVD: < 130 mmHg systolic.\n"
            "- High-risk adults (Diabetes, CKD, high CVD risk): < 130 mmHg systolic."
        ),
        consensus=[
            "Both guidelines agree on the standard target of < 140/90 mmHg for general adult hypertension.",
            "Both recognize that treatment targets should be balanced against postural hypotension and frailty.",
        ],
        differences=[
            "NICE uses age 80 as a primary relaxation threshold (< 150/90 mmHg).",
            "WHO recommends a more intensive systolic target (< 130 mmHg) for patients with established CVD or high risk.",
        ],
        nice_chunk_ids=["nice_ng136_1.5_c019"],
        who_chunk_ids=["who_hypertension_3.5_c009", "who_hypertension_3.5_c010"],
        clinical_takeaway="NICE adjusts targets primarily by age (<80 vs >=80), while WHO adjusts targets by underlying cardiovascular risk and disease.",
    ),
    "diagnostic_confirmation": GuidelineComparisonCard(
        topic="Diagnosis & Out-of-Office Blood Pressure Confirmation",
        topic_description="Requirements for confirming a diagnosis of hypertension before starting lifelong medication.",
        nice_recommendation=(
            "Mandates confirming clinic BP >= 140/90 with Ambulatory Blood Pressure Monitoring (ABPM) "
            "or Home Blood Pressure Monitoring (HBPM) before diagnosing Stage 1 hypertension, unless Stage 3 severe."
        ),
        who_recommendation=(
            "Allows diagnosis based on repeat clinic measurements across multiple visits when ABPM/HBPM is unavailable, "
            "to ensure broad accessibility in low-to-middle income settings."
        ),
        consensus=[
            "Both agree that a single isolated clinic reading is insufficient to diagnose hypertension (except severe Stage 3).",
            "Both agree that out-of-office measurement (ABPM/HBPM) is the gold standard for ruling out white-coat hypertension.",
        ],
        differences=[
            "NICE requires ABPM/HBPM as standard care in the UK healthcare system.",
            "WHO provides pragmatic clinic-based diagnostic protocols for healthcare settings lacking ABPM equipment.",
        ],
        nice_chunk_ids=["nice_ng136_1.2_c011"],
        who_chunk_ids=["who_hypertension_3.1_c005"],
        clinical_takeaway="Use ABPM/HBPM whenever accessible (NICE gold standard); if unavailable, follow WHO multi-visit clinic confirmation.",
    ),
}


def get_all_comparison_topics() -> list[dict[str, Any]]:
    """Return all available guideline comparison summaries."""
    return [card.to_dict() for card in TOPIC_COMPARISONS.values()]


def get_comparison_for_topic(topic_key: str) -> dict[str, Any] | None:
    """Retrieve comparison card for a specific clinical topic."""
    card = TOPIC_COMPARISONS.get(topic_key)
    if card:
        return card.to_dict()
    return None
