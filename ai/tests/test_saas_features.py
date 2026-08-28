"""
Test Suite for SaaS Features: Vignette Analyzer, Guideline Comparison, Auth & Streaming.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.auth import API_KEYS_STORE, SubscriptionTier, generate_new_api_key
from backend.main import app
from ai.comparison import get_all_comparison_topics, get_comparison_for_topic
from ai.vignette import PatientParameters, analyze_patient_vignette


@pytest.fixture
def client():
    return TestClient(app)


# ============================================================
# PATIENT VIGNETTE UNIT & API TESTS
# ============================================================

def test_vignette_step1_young_non_black():
    """Adult < 55 with Stage 1 and target organ damage -> Step 1 ACE-i/ARB."""
    patient = PatientParameters(
        age=45,
        systolic_bp=155,
        diastolic_bp=96,
        has_type2_diabetes=False,
        is_black_african_or_caribbean=False,
        has_target_organ_damage=True,
    )
    result = analyze_patient_vignette(patient)
    assert result.bp_stage == "Stage 1 Hypertension"
    assert result.treatment_indicated is True
    assert result.recommended_step == 1
    assert "ACE inhibitor" in result.recommended_medications[0]
    assert result.target_bp.startswith("< 140/90")


def test_vignette_stage1_low_risk_lifestyle():
    """Adult < 80 with Stage 1 without target organ damage or CVD risk -> Lifestyle advice (Step 0)."""
    patient = PatientParameters(
        age=45,
        systolic_bp=145,
        diastolic_bp=92,
        has_type2_diabetes=False,
        has_target_organ_damage=False,
        has_established_cvd=False,
    )
    result = analyze_patient_vignette(patient)
    assert result.bp_stage == "Stage 1 Hypertension"
    assert result.treatment_indicated is False
    assert result.recommended_step == 0
    assert "Lifestyle" in result.recommended_medications[0]


def test_vignette_step1_older_or_black_african():
    """Adult >= 55 or Black African/Caribbean ancestry -> Step 1 CCB."""
    patient = PatientParameters(
        age=58,
        systolic_bp=165,
        diastolic_bp=102,
        is_black_african_or_caribbean=True,
    )
    result = analyze_patient_vignette(patient)
    assert result.bp_stage == "Stage 2 Hypertension"
    assert result.treatment_indicated is True
    assert result.recommended_step == 1
    assert "Calcium Channel Blocker" in result.recommended_medications[0]


def test_vignette_step1_diabetes():
    """Adult with Type 2 Diabetes -> Step 1 ACE-i/ARB regardless of age/ethnicity."""
    patient = PatientParameters(
        age=62,
        systolic_bp=152,
        diastolic_bp=94,
        has_type2_diabetes=True,
        is_black_african_or_caribbean=True,
    )
    result = analyze_patient_vignette(patient)
    assert result.recommended_step == 1
    assert "ACE inhibitor" in result.recommended_medications[0]


def test_vignette_step4_resistant_hypertension_potassium():
    """Step 4 resistant hypertension check based on potassium level."""
    # Low K+ (<= 4.5) -> Spironolactone
    p_low_k = PatientParameters(
        age=52,
        systolic_bp=148,
        diastolic_bp=92,
        current_treatment_step=3,
        potassium_mmol_l=4.1,
    )
    res_low = analyze_patient_vignette(p_low_k)
    assert res_low.recommended_step == 4
    assert "Spironolactone" in res_low.recommended_medications[0]

    # High K+ (> 4.5) -> Alpha/Beta-blocker
    p_high_k = PatientParameters(
        age=52,
        systolic_bp=148,
        diastolic_bp=92,
        current_treatment_step=3,
        potassium_mmol_l=4.9,
    )
    res_high = analyze_patient_vignette(p_high_k)
    assert res_high.recommended_step == 4
    assert "Alpha-blocker" in res_high.recommended_medications[0] or "Beta-blocker" in res_high.recommended_medications[0]


def test_vignette_pregnancy_safety_guardrail():
    """Pregnancy should trigger critical safety warning flag."""
    patient = PatientParameters(
        age=32,
        systolic_bp=150,
        diastolic_bp=95,
        is_pregnant=True,
    )
    result = analyze_patient_vignette(patient)
    assert any("pregnant" in flag.lower() for flag in result.warning_flags)


def test_api_vignette_endpoint(client):
    """Test POST /api/v1/vignette."""
    payload = {
        "age": 50,
        "systolic_bp": 158,
        "diastolic_bp": 98,
        "is_abpm_or_hbpm": False,
        "has_type2_diabetes": False,
        "is_black_african_or_caribbean": False,
        "has_target_organ_damage": True,
        "has_established_cvd": False,
        "has_renal_disease_or_ckd": False,
    }
    response = client.post("/api/v1/vignette", json=payload, headers={"X-API-Key": "med_demo_live_2026"})
    assert response.status_code == 200
    data = response.json()
    assert data["bp_stage"] == "Stage 1 Hypertension"
    assert data["treatment_indicated"] is True
    assert len(data["nice_citations"]) > 0


# ============================================================
# MULTI-GUIDELINE COMPARISON TESTS
# ============================================================

def test_comparison_topics():
    """Verify comparison cards for key topics."""
    topics = get_all_comparison_topics()
    assert len(topics) >= 4

    drug_comp = get_comparison_for_topic("first_line_drugs")
    assert drug_comp is not None
    assert len(drug_comp["consensus"]) >= 2
    assert len(drug_comp["differences"]) >= 1


def test_api_comparison_endpoints(client):
    """Test GET /api/v1/compare and GET /api/v1/compare/first_line_drugs."""
    resp_all = client.get("/api/v1/compare")
    assert resp_all.status_code == 200
    data_all = resp_all.json()
    assert len(data_all) >= 4

    resp_one = client.get("/api/v1/compare/first_line_drugs")
    assert resp_one.status_code == 200
    data_one = resp_one.json()
    assert data_one["topic"] == "First-Line Pharmacological Treatment"


# ============================================================
# SAAS AUTH & USAGE TESTS
# ============================================================

def test_auth_create_and_verify_key(client):
    """Test API key creation and usage tracking."""
    create_payload = {
        "owner_name": "Dr. Sarah Jenkins",
        "organization": "London Cardio Clinic",
        "tier": "clinical_pro",
    }
    create_resp = client.post("/api/v1/auth/keys", json=create_payload)
    assert create_resp.status_code == 200
    key_data = create_resp.json()
    new_key = key_data["key"]
    assert new_key.startswith("med_")
    assert key_data["daily_quota"] == 1000

    # Query usage with the new key
    usage_resp = client.get("/api/v1/auth/usage", headers={"X-API-Key": new_key})
    assert usage_resp.status_code == 200
    usage_data = usage_resp.json()
    assert usage_data["owner_name"] == "Dr. Sarah Jenkins"
    assert usage_data["daily_quota"] == 1000
