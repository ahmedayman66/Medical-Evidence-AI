"""
Tests for ingestion components: text cleaning, page extraction, and section detection.
"""

from __future__ import annotations

import pytest
from ai.ingestion.clean import clean_text, clean_nice_page, clean_who_page, normalize_bullets, fix_known_extraction_artifacts
from ai.ingestion.models import PageDocument
from ai.ingestion.section_detection import build_section_segments


def test_clean_text_nice_footer_removal() -> None:
    sample_text = (
        "1.1 Measuring blood pressure\n"
        "Take a blood pressure reading.\n"
        "Hypertension in adults: diagnosis and management (NG136)\n"
        "© NICE 2019. All rights reserved.\n"
        "Page 5 of 52"
    )
    cleaned = clean_nice_page(sample_text)
    assert "Take a blood pressure reading." in cleaned
    assert "© NICE" not in cleaned
    assert "Page 5 of 52" not in cleaned


def test_clean_text_who_header_removal() -> None:
    sample_text = (
        "GUIDELINE FOR THE PHARMACOLOGICAL TREATMENT OF HYPERTENSION IN ADULTS\n"
        "1. RECOMMENDATION ON BLOOD PRESSURE THRESHOLD\n"
        "WHO recommends initiation of pharmacological antihypertensive treatment."
    )
    cleaned = clean_who_page(sample_text)
    assert "GUIDELINE FOR THE PHARMACOLOGICAL TREATMENT" not in cleaned
    assert "1. RECOMMENDATION ON BLOOD PRESSURE THRESHOLD" in cleaned


def test_clean_bullets_and_artifacts() -> None:
    text = "[ Recommendation text with inter nal and Exter nal Gr oup"
    fixed = fix_known_extraction_artifacts(text)
    assert "internal" in fixed
    assert "External" in fixed
    assert "Group" in fixed

    bullet_fixed = normalize_bullets(fixed)
    assert bullet_fixed.startswith("- ")


def test_page_document_dataclass() -> None:
    page = PageDocument(
        document_id="nice_ng136",
        page_number=1,
        raw_text="Raw text",
        clean_text="Clean text",
    )
    assert page.document_id == "nice_ng136"
    assert page.page_number == 1
    assert page.clean_text == "Clean text"


def test_section_segmentation() -> None:
    sample_pages = [
        {
            "document_id": "nice_ng136",
            "page_number": 5,
            "raw_text": "1.1 Measuring blood pressure\n1.1.1 When measuring blood pressure...",
            "clean_text": "1.1 Measuring blood pressure\n1.1.1 When measuring blood pressure in the clinic...",
        }
    ]
    segments = build_section_segments(sample_pages)
    assert len(segments) >= 1
    assert segments[0].document_id == "nice_ng136"
    assert segments[0].section_number == "1.1"
    assert "Measuring blood pressure" in segments[0].section_title
