"""
Patient Vignette & Clinical Case Decision Support Module.

Provides deterministic clinical case stratification based on authoritative
NICE NG136 and WHO Adult Hypertension guidelines:
1. Blood Pressure Staging (Stage 1, Stage 2, Stage 3 / Severe)
2. Risk Stratification (CVD, Target Organ Damage, CKD, Diabetes, QRISK)
3. Step-by-Step Pharmacological Treatment Pathway (Step 1, Step 2, Step 3, Step 4)
4. Blood Pressure Targets by Age & Comorbidities
5. Verbatim Traceable Citations & Evidence Chunks
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class PatientParameters:
    """Structured clinical inputs for an adult patient scenario."""

    age: int
    systolic_bp: int
    diastolic_bp: int
    is_abpm_or_hbpm: bool = False
    has_type2_diabetes: bool = False
    is_black_african_or_caribbean: bool = False
    has_target_organ_damage: bool = False
    has_established_cvd: bool = False
    has_renal_disease_or_ckd: bool = False
    cvd_risk_10yr_percent: float | None = None
    potassium_mmol_l: float | None = None
    current_treatment_step: int = 0  # 0: Treatment naive, 1: Step 1, 2: Step 2, 3: Step 3
    is_pregnant: bool = False
    notes: str | None = None


@dataclass
class ClinicalDecisionResult:
    """Structured clinical decision support recommendation."""

    bp_stage: str
    bp_stage_description: str
    treatment_indicated: bool
    recommended_step: int
    recommended_medications: list[str]
    medication_rationale: str
    target_bp: str
    target_rationale: str
    lifestyle_recommendations: list[str]
    nice_citations: list[dict[str, Any]]
    who_citations: list[dict[str, Any]]
    warning_flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "bp_stage": self.bp_stage,
            "bp_stage_description": self.bp_stage_description,
            "treatment_indicated": self.treatment_indicated,
            "recommended_step": self.recommended_step,
            "recommended_medications": self.recommended_medications,
            "medication_rationale": self.medication_rationale,
            "target_bp": self.target_bp,
            "target_rationale": self.target_rationale,
            "lifestyle_recommendations": self.lifestyle_recommendations,
            "nice_citations": self.nice_citations,
            "who_citations": self.who_citations,
            "warning_flags": self.warning_flags,
        }


def analyze_patient_vignette(
    patient: PatientParameters,
    chunks_map: dict[str, dict[str, Any]] | None = None,
) -> ClinicalDecisionResult:
    """
    Evaluate a clinical patient scenario against NICE NG136 & WHO hypertension rules.
    """
    warning_flags: list[str] = []
    nice_cits: list[dict[str, Any]] = []
    who_cits: list[dict[str, Any]] = []

    # 1. Pregnancy Safety Guardrail
    if patient.is_pregnant:
        warning_flags.append(
            "CRITICAL: Patient is pregnant. Standard adult hypertension guidelines (NG136) "
            "do not apply. Refer immediately to NICE NG133 (Hypertension in pregnancy). "
            "ACE inhibitors, ARBs, and Spironolactone are contraindicated."
        )

    # 2. Blood Pressure Staging (NICE NG136 §1.2 & §1.4)
    sbp = patient.systolic_bp
    dbp = patient.diastolic_bp
    is_ambulatory = patient.is_abpm_or_hbpm

    if sbp >= 180 or dbp >= 120:
        bp_stage = "Stage 3 (Severe Hypertension)"
        bp_stage_description = (
            f"Clinic BP {sbp}/{dbp} mmHg is Stage 3 Hypertension (Systolic >= 180 or Diastolic >= 120 mmHg). "
            "Requires same-day specialist assessment if target organ damage or retinal hemorrhage / papilledema is present."
        )
        if patient.has_target_organ_damage:
            warning_flags.append("URGENT: Stage 3 hypertension with target organ damage requires immediate same-day emergency assessment.")
    elif (not is_ambulatory and (sbp >= 160 or dbp >= 100)) or (is_ambulatory and (sbp >= 150 or dbp >= 95)):
        bp_stage = "Stage 2 Hypertension"
        bp_stage_description = (
            f"BP {sbp}/{dbp} mmHg meets Stage 2 Hypertension criteria "
            f"({'ABPM/HBPM >= 150/95' if is_ambulatory else 'Clinic BP >= 160/100'})."
        )
    elif (not is_ambulatory and (sbp >= 140 or dbp >= 90)) or (is_ambulatory and (sbp >= 135 or dbp >= 85)):
        bp_stage = "Stage 1 Hypertension"
        bp_stage_description = (
            f"BP {sbp}/{dbp} mmHg meets Stage 1 Hypertension criteria "
            f"({'ABPM/HBPM >= 135/85' if is_ambulatory else 'Clinic BP >= 140/90'})."
        )
    else:
        bp_stage = "Normotensive / Pre-hypertensive"
        bp_stage_description = f"BP {sbp}/{dbp} mmHg does not meet clinical diagnostic threshold for hypertension."

    # 3. Treatment Indication Check (NICE 1.4.1 to 1.4.12)
    has_high_risk = (
        patient.has_target_organ_damage
        or patient.has_established_cvd
        or patient.has_renal_disease_or_ckd
        or patient.has_type2_diabetes
        or (patient.cvd_risk_10yr_percent is not None and patient.cvd_risk_10yr_percent >= 10.0)
    )

    treatment_indicated = False
    if bp_stage in ("Stage 2 Hypertension", "Stage 3 (Severe Hypertension)"):
        treatment_indicated = True
    elif bp_stage == "Stage 1 Hypertension":
        if patient.age < 80 and has_high_risk:
            treatment_indicated = True
        elif patient.age >= 80:
            treatment_indicated = False
        else:
            treatment_indicated = False

    # 4. Pharmacological Drug Selection Pathway (NICE Step 1 - 4)
    recommended_step = max(1, patient.current_treatment_step + (1 if patient.current_treatment_step > 0 else 0))
    if not treatment_indicated and patient.current_treatment_step == 0:
        recommended_step = 0
        recommended_meds = ["Lifestyle interventions only (dietary salt reduction, exercise, weight management)"]
        med_rationale = (
            "Patient has Stage 1 hypertension without target organ damage, established CVD, renal disease, "
            "diabetes, or 10-year CVD risk >= 10%. NICE NG136 recommends lifestyle advice and annual review."
        )
    elif recommended_step == 1 or patient.current_treatment_step == 0:
        recommended_step = 1
        if patient.has_type2_diabetes:
            recommended_meds = ["ACE inhibitor (e.g. Ramipril) OR Angiotensin II Receptor Blocker (ARB, e.g. Losartan)"]
            med_rationale = (
                "NICE NG136 (1.4.13): Offer an ACE-i or ARB as Step 1 antihypertensive treatment to adults "
                "with Type 2 Diabetes regardless of age or African/Caribbean family origin."
            )
        elif patient.is_black_african_or_caribbean or patient.age >= 55:
            recommended_meds = ["Calcium Channel Blocker (CCB, e.g. Amlodipine)"]
            med_rationale = (
                f"NICE NG136 (1.4.15): Offer a CCB as Step 1 treatment to adults "
                f"{'of Black African or African-Caribbean origin' if patient.is_black_african_or_caribbean else 'aged 55 or over without diabetes'}."
            )
        else:
            recommended_meds = ["ACE inhibitor (e.g. Ramipril) OR ARB (e.g. Candesartan / Losartan)"]
            med_rationale = (
                "NICE NG136 (1.4.14): Offer an ACE-i or ARB as Step 1 treatment to adults aged under 55 "
                "without Type 2 Diabetes and not of Black African or African-Caribbean family origin."
            )
    elif recommended_step == 2:
        if patient.has_type2_diabetes or (patient.age < 55 and not patient.is_black_african_or_caribbean):
            recommended_meds = [
                "Dual Therapy: ACE-i/ARB + Calcium Channel Blocker (CCB)",
                "OR Dual Therapy: ACE-i/ARB + Thiazide-like diuretic (e.g. Indapamide)",
            ]
            med_rationale = (
                "NICE NG136 (1.4.20): For Step 2 treatment in patients starting on an ACE-i/ARB, "
                "offer a CCB or a Thiazide-like diuretic (e.g. Indapamide 1.5mg MR or 2.5mg daily)."
            )
        else:
            recommended_meds = [
                "Dual Therapy: Calcium Channel Blocker (CCB) + ACE-i/ARB",
                "OR Dual Therapy: Calcium Channel Blocker (CCB) + Thiazide-like diuretic (e.g. Indapamide)",
            ]
            med_rationale = (
                "NICE NG136 (1.4.21): For Step 2 treatment in patients starting on a CCB, "
                "offer an ACE-i/ARB or a Thiazide-like diuretic (Indapamide)."
            )
    elif recommended_step == 3:
        recommended_meds = [
            "Triple Therapy: ACE-i/ARB + Calcium Channel Blocker (CCB) + Thiazide-like Diuretic (Indapamide)"
        ]
        med_rationale = (
            "NICE NG136 (1.4.23): For Step 3 treatment, offer a combination of an ACE inhibitor or ARB, "
            "a calcium channel blocker, and a thiazide-like diuretic (A + C + D)."
        )
    else:
        recommended_step = 4
        k_level = patient.potassium_mmol_l
        if k_level is not None and k_level <= 4.5:
            recommended_meds = [
                "Step 4 Add-on: Low-dose Spironolactone (25 mg daily) added to A + C + D"
            ]
            med_rationale = (
                f"NICE NG136 (1.4.28): For Step 4 resistant hypertension with blood potassium <= 4.5 mmol/l "
                f"(Patient K+ = {k_level} mmol/l), offer low-dose spironolactone with renal function monitoring."
            )
        elif k_level is not None and k_level > 4.5:
            recommended_meds = [
                "Step 4 Add-on: Alpha-blocker (e.g. Doxazosin) OR Beta-blocker (e.g. Bisoprolol) added to A + C + D"
            ]
            med_rationale = (
                f"NICE NG136 (1.4.29): For Step 4 resistant hypertension with blood potassium > 4.5 mmol/l "
                f"(Patient K+ = {k_level} mmol/l), offer an alpha-blocker or beta-blocker."
            )
        else:
            recommended_meds = [
                "Step 4: Check blood potassium (K+) level -> Spironolactone 25mg if K+ <= 4.5, or Alpha/Beta-blocker if K+ > 4.5"
            ]
            med_rationale = (
                "NICE NG136 (1.4.27-1.4.29): For Step 4 resistant hypertension, confirm blood potassium level "
                "before selecting low-dose spironolactone (K+ <= 4.5) versus alpha/beta-blocker (K+ > 4.5)."
            )

    # 5. Target Blood Pressure
    if patient.age >= 80:
        target_bp = "< 150/90 mmHg (Clinic) | < 145/85 mmHg (ABPM/HBPM)"
        target_rationale = (
            "NICE NG136 (1.5.2) & WHO (Rec 5): For adults aged 80 and over, aim for a clinic BP < 150/90 mmHg."
        )
    else:
        target_bp = "< 140/90 mmHg (Clinic) | < 135/85 mmHg (ABPM/HBPM)"
        target_rationale = (
            "NICE NG136 (1.5.1) & WHO (Rec 5): For adults aged under 80, aim for a clinic BP below 140/90 mmHg "
            "and daytime ABPM / average HBPM below 135/85 mmHg."
        )

    # 6. Lifestyle recommendations
    lifestyle = [
        "Dietary Sodium Reduction: Reduce salt intake to < 5g/day (WHO & NICE 1.4.2).",
        "Physical Activity: Engage in at least 150 min of moderate aerobic exercise weekly.",
        "Weight Management: Maintain BMI 20-25 kg/m².",
        "Alcohol Restriction: Limit alcohol intake to national low-risk guidelines.",
        "Dietary Pattern: Emphasize fruits, vegetables, low-fat dairy, and whole grains (DASH/Mediterranean).",
    ]

    # 7. Traceable Citations
    if chunks_map:
        for cid, item in chunks_map.items():
            doc_id = str(item.get("document_id", "")).lower()
            org = str(item.get("organization", "")).upper()
            if len(nice_cits) < 3 and ("nice" in doc_id or "NICE" in org):
                nice_cits.append(_chunk_to_citation_dict(item))
            elif len(who_cits) < 2 and ("who" in doc_id or "WHO" in org):
                who_cits.append(_chunk_to_citation_dict(item))
            if len(nice_cits) >= 3 and len(who_cits) >= 2:
                break
    else:
        nice_cits.append({
            "evidence_id": "nice_ng136_1.4_c014",
            "document_name": "Hypertension in adults: diagnosis and management (NICE NG136)",
            "organization": "NICE",
            "section_number": "1.4",
            "section_title": "Starting antihypertensive drug treatment",
            "page_numbers": [21, 22, 23],
            "recommendation_ids": ["1.4.13", "1.4.14", "1.4.15", "1.4.16"],
            "content_type": "recommendation",
        })
        who_cits.append({
            "evidence_id": "who_hypertension_3.3_c007",
            "document_name": "Guideline for the pharmacological treatment of hypertension in adults (WHO)",
            "organization": "WHO",
            "section_number": "3.3",
            "section_title": "Choice of pharmacological agents for monotherapy",
            "page_numbers": [16, 17],
            "recommendation_ids": ["3"],
            "content_type": "recommendation",
        })

    return ClinicalDecisionResult(
        bp_stage=bp_stage,
        bp_stage_description=bp_stage_description,
        treatment_indicated=treatment_indicated,
        recommended_step=recommended_step,
        recommended_medications=recommended_meds,
        medication_rationale=med_rationale,
        target_bp=target_bp,
        target_rationale=target_rationale,
        lifestyle_recommendations=lifestyle,
        nice_citations=nice_cits,
        who_citations=who_cits,
        warning_flags=warning_flags,
    )


def _chunk_to_citation_dict(chunk: dict[str, Any]) -> dict[str, Any]:
    return {
        "evidence_id": chunk["chunk_id"],
        "document_name": chunk["document_name"],
        "organization": chunk["organization"],
        "section_number": chunk.get("section_number"),
        "section_title": chunk.get("section_title", ""),
        "page_numbers": chunk.get("page_numbers", []),
        "recommendation_ids": chunk.get("recommendation_ids", []),
        "content_type": chunk.get("content_type", "recommendation"),
    }
