"""
End-to-end clinical PDF ingestion pipeline.

Stages:
1. Extract & Clean Pages (PDF -> pages.jsonl, page_inventory.csv)
2. Detect & Segment Sections (pages.jsonl + page_scope.yaml -> section_segments.jsonl)
3. Build Section-Aware Chunks (section_segments.jsonl + scope.yaml -> chunks.jsonl)
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from ai.configs.settings import Settings, get_settings
from ai.ingestion.clean import clean_text
from ai.ingestion.models import PageDocument
from ai.ingestion.section_detection import build_section_segments
from ai.ingestion.chunker import (
    ChunkingConfig,
    build_content_units,
    group_segments_by_section,
    pack_units_into_chunks,
    remove_heading_only_units,
)
from ai.utils import ensure_dir, load_jsonl, load_yaml, save_jsonl, setup_logger

logger = setup_logger("ingestion_pipeline")


DOCUMENTS = [
    {"document_id": "nice_ng136", "filename": "nice_ng136.pdf"},
    {"document_id": "who_hypertension", "filename": "who_hypertension.pdf"},
]


def extract_pages(
    raw_dir: Path,
    pages_output: Path,
    inventory_output: Path,
) -> list[PageDocument]:
    """Extract and clean raw PDF pages from source documents."""
    all_pages: list[PageDocument] = []
    inventory: list[dict[str, Any]] = []

    for doc in DOCUMENTS:
        doc_id = doc["document_id"]
        pdf_path = raw_dir / doc["filename"]

        if not pdf_path.exists():
            raise FileNotFoundError(f"Source PDF not found: {pdf_path}")

        logger.info(f"Extracting: {pdf_path.name}")
        reader = PdfReader(pdf_path)

        for idx, page in enumerate(reader.pages, start=1):
            raw_text = page.extract_text() or ""
            cleaned = clean_text(raw_text, document_id=doc_id)

            page_doc = PageDocument(
                document_id=doc_id,
                page_number=idx,
                raw_text=raw_text,
                clean_text=cleaned,
            )
            all_pages.append(page_doc)

            clean_val = cleaned or ""
            non_empty = [l.strip() for l in clean_val.splitlines() if l.strip()]
            inventory.append({
                "document_id": doc_id,
                "page_number": idx,
                "raw_chars": len(raw_text),
                "clean_chars": len(clean_val),
                "is_empty": not bool(clean_val),
                "first_line": non_empty[0][:150] if non_empty else "",
                "last_line": non_empty[-1][:150] if non_empty else "",
            })

    # Save pages.jsonl
    save_jsonl(
        [
            {
                "document_id": p.document_id,
                "page_number": p.page_number,
                "raw_text": p.raw_text,
                "clean_text": p.clean_text,
            }
            for p in all_pages
        ],
        pages_output,
    )

    # Save page_inventory.csv
    ensure_dir(inventory_output)
    with inventory_output.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["document_id", "page_number", "raw_chars", "clean_chars", "is_empty", "first_line", "last_line"],
        )
        writer.writeheader()
        writer.writerows(inventory)

    logger.info(f"Saved {len(all_pages)} pages to {pages_output}")
    logger.info(f"Saved page inventory to {inventory_output}")
    return all_pages


def _expand_ranges(ranges: list[list[int]]) -> set[int]:
    pages: set[int] = set()
    for start, end in ranges:
        pages.update(range(start, end + 1))
    return pages


def detect_sections(
    pages_input: Path,
    page_scope_path: Path,
    segments_output: Path,
) -> list[dict[str, Any]]:
    """Segment eligible pages into logical section blocks."""
    scope_data = load_yaml(page_scope_path)
    eligible_pages_map: dict[str, set[int]] = {}

    for doc_id, doc_cfg in scope_data.get("documents", {}).items():
        pages = set()
        for cat in ("in_scope", "supporting"):
            pages.update(_expand_ranges(doc_cfg.get(cat, [])))
        eligible_pages_map[doc_id] = pages

    pages_by_doc: dict[str, list[dict[str, Any]]] = {}
    for page in load_jsonl(pages_input):
        doc_id = page["document_id"]
        p_num = page["page_number"]
        if p_num in eligible_pages_map.get(doc_id, set()):
            pages_by_doc.setdefault(doc_id, []).append(page)

    for doc_id in pages_by_doc:
        pages_by_doc[doc_id].sort(key=lambda p: p["page_number"])

    all_segments: list[dict[str, Any]] = []

    for doc_id, pages in pages_by_doc.items():
        raw_segments = build_section_segments(pages)
        for seg in raw_segments:
            serialized = {
                "document_id": seg.document_id,
                "page_number": seg.page_number,
                "section_number": seg.section_number,
                "section_title": seg.section_title,
                "start_line": seg.start_line,
                "end_line": seg.end_line,
                "text": seg.text,
                "recommendations": [
                    {
                        "recommendation_id": r.recommendation_id,
                        "title": r.title,
                        "page_number": r.page_number,
                        "start_line": r.start_line,
                    }
                    for r in seg.recommendations
                ],
            }
            all_segments.append(serialized)

    save_jsonl(all_segments, segments_output)
    logger.info(f"Segmented {len(all_segments)} section blocks to {segments_output}")
    return all_segments


def _create_chunk_id(document_id: str, chunk: Any) -> str:
    section_part = chunk.section_number if chunk.section_number else "special"
    return f"{document_id}_{section_part}_c{chunk.chunk_index:03d}"


def build_chunks(
    segments_input: Path,
    scope_config_path: Path,
    chunks_output: Path,
    chunking_config: ChunkingConfig | None = None,
) -> list[dict[str, Any]]:
    """Construct section-aware chunks from section segments."""
    if chunking_config is None:
        settings = get_settings()
        chunking_config = ChunkingConfig(
            min_tokens=settings.ingestion.chunking.min_tokens,
            target_tokens=settings.ingestion.chunking.target_tokens,
            max_tokens=settings.ingestion.chunking.max_tokens,
            overlap_tokens=settings.ingestion.chunking.overlap_tokens,
        )

    scope_config = load_yaml(scope_config_path)
    source_map = {d["id"]: d for d in scope_config.get("documents", [])}

    segments_by_doc: dict[str, list[dict[str, Any]]] = {}
    for seg in load_jsonl(segments_input):
        segments_by_doc.setdefault(seg["document_id"], []).append(seg)

    for doc_id in segments_by_doc:
        segments_by_doc[doc_id].sort(key=lambda r: (r["page_number"], r["start_line"]))

    all_chunks: list[dict[str, Any]] = []

    for doc_id, segments in segments_by_doc.items():
        source_info = source_map.get(doc_id)
        if not source_info:
            raise ValueError(f"Missing document metadata for {doc_id} in {scope_config_path}")

        grouped = group_segments_by_section(segments)
        chunk_index = 1

        for section_key, sec_segments in grouped.items():
            units = build_content_units(sec_segments)
            units = remove_heading_only_units(units)
            if not units:
                continue

            doc_chunks = pack_units_into_chunks(
                units=units,
                document_id=doc_id,
                starting_index=chunk_index,
                config=chunking_config,
            )

            for chk in doc_chunks:
                serialized = {
                    "chunk_id": _create_chunk_id(doc_id, chk),
                    "document_id": chk.document_id,
                    "document_name": source_info["title"],
                    "organization": source_info["organization"],
                    "source_url": source_info["source_url"],
                    "section_number": chk.section_number,
                    "section_title": chk.section_title,
                    "text": chk.text,
                    "page_number": chk.page_numbers[0] if chk.page_numbers else None,
                    "page_numbers": chk.page_numbers,
                    "recommendation_ids": chk.recommendation_ids,
                    "token_count_estimate": chk.token_count,
                    "chunk_index": chk.chunk_index,
                    "split_recommendation": chk.split_recommendation,
                    "content_type": "recommendation" if chk.recommendation_ids else "supporting",
                }
                all_chunks.append(serialized)

            chunk_index += len(doc_chunks)

    save_jsonl(all_chunks, chunks_output)
    logger.info(f"Built {len(all_chunks)} chunks to {chunks_output}")
    return all_chunks


def run_ingestion(settings: Settings | None = None) -> None:
    """Execute the complete ingestion pipeline."""
    if settings is None:
        settings = get_settings()

    logger.info("=" * 70)
    logger.info("STARTING CLINICAL INGESTION PIPELINE")
    logger.info("=" * 70)

    # 1. Pages
    extract_pages(
        raw_dir=settings.paths.raw_dir,
        pages_output=settings.paths.pages_file,
        inventory_output=settings.paths.page_inventory_file,
    )

    # 2. Sections
    detect_sections(
        pages_input=settings.paths.pages_file,
        page_scope_path=settings.ingestion.page_scope_config,
        segments_output=settings.paths.section_segments_file,
    )

    # 3. Chunks
    chk_cfg = ChunkingConfig(
        min_tokens=settings.ingestion.chunking.min_tokens,
        target_tokens=settings.ingestion.chunking.target_tokens,
        max_tokens=settings.ingestion.chunking.max_tokens,
        overlap_tokens=settings.ingestion.chunking.overlap_tokens,
    )
    build_chunks(
        segments_input=settings.paths.section_segments_file,
        scope_config_path=settings.ingestion.scope_config,
        chunks_output=settings.paths.chunks_file,
        chunking_config=chk_cfg,
    )

    logger.info("=" * 70)
    logger.info("INGESTION PIPELINE COMPLETED SUCCESSFULLY")
    logger.info("=" * 70)
