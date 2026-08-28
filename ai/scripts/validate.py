"""
Validation Tool for medical-evidence-rag.

Validates:
1. Chunk structural constraints & token length limits
2. Metadata completeness and section segment traceability
3. Vector embedding shapes, unit normalization, and chunk ID alignment
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path

# Ensure repository root is on sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import numpy as np

from ai.configs.settings import Settings, get_settings
from ai.utils import load_json, load_jsonl, load_npz_embeddings


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
elif sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
    )

MIN_TOKENS = 400
MAX_TOKENS = 1200

REQUIRED_METADATA_FIELDS = [
    "chunk_id",
    "document_id",
    "document_name",
    "organization",
    "source_url",
    "section_title",
    "text",
    "page_number",
    "page_numbers",
    "recommendation_ids",
    "token_count_estimate",
    "chunk_index",
    "split_recommendation",
    "content_type",
]


def validate_chunks(chunks_path: Path | str | None = None) -> bool:
    """Verify structural integrity and token counts of chunks.jsonl."""
    settings = get_settings()
    path = Path(chunks_path or settings.paths.chunks_file)

    if not path.exists():
        print(f"Error: Chunks file not found at {path}")
        return False

    chunks = load_jsonl(path)
    print("=" * 80)
    print("CHUNK STRUCTURAL VALIDATION")
    print(f"Target file : {path}")
    print("=" * 80)

    errors: list[str] = []
    warnings: list[str] = []
    chunk_ids: set[str] = set()

    for chunk in chunks:
        cid = chunk.get("chunk_id")
        if not cid:
            errors.append("Missing chunk_id")
        elif cid in chunk_ids:
            errors.append(f"Duplicate chunk_id: {cid}")
        else:
            chunk_ids.add(cid)

        for field in ("chunk_id", "document_id", "document_name", "organization", "section_title", "text"):
            if not chunk.get(field):
                errors.append(f"{cid}: missing required text field '{field}'")

        text = chunk.get("text", "")
        if not text.strip():
            errors.append(f"{cid}: empty text payload")

        tokens = chunk.get("token_count_estimate") or chunk.get("token_count")
        if isinstance(tokens, int):
            if tokens > MAX_TOKENS:
                errors.append(f"{cid}: token count {tokens} exceeds max {MAX_TOKENS}")
            elif tokens < MIN_TOKENS:
                warnings.append(f"{cid}: token count {tokens} below {MIN_TOKENS} (atomic unit)")

    print(f"Total chunks : {len(chunks)}")
    print(f"Unique IDs   : {len(chunk_ids)}")
    print(f"Errors       : {len(errors)}")
    print(f"Warnings     : {len(warnings)}")
    print("-" * 80)

    if errors:
        print("\n❌ ERRORS FOUND:")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print("\n✅ All chunk structural constraints passed.")
        return True


def validate_metadata(
    chunks_path: Path | str | None = None,
    segments_path: Path | str | None = None,
) -> bool:
    """Verify metadata traceability from section segments to chunks."""
    settings = get_settings()
    c_path = Path(chunks_path or settings.paths.chunks_file)
    s_path = Path(segments_path or settings.paths.section_segments_file)

    if not c_path.exists() or not s_path.exists():
        print(f"Error: Required files not found: {c_path} or {s_path}")
        return False

    chunks = load_jsonl(c_path)
    segments = load_jsonl(s_path)

    print("=" * 80)
    print("METADATA & TRACEABILITY VALIDATION")
    print(f"Chunks path   : {c_path}")
    print(f"Segments path : {s_path}")
    print("=" * 80)

    section_lookup = {
        (
            seg["document_id"],
            seg.get("section_number"),
            seg["section_title"],
            seg["page_number"],
        )
        for seg in segments
    }

    errors: list[str] = []

    for chunk in chunks:
        cid = chunk.get("chunk_id", "<missing>")
        meta = chunk.get("metadata", {})

        # Source URL
        url = chunk.get("source_url") or meta.get("source_url", "")
        if url and not re.match(r"^https?://", url, re.IGNORECASE):
            errors.append(f"{cid}: invalid source_url '{url}'")

        # Page metadata
        p_num = chunk.get("page_number") or meta.get("page_number", 1)
        p_nums = chunk.get("page_numbers") or meta.get("page_numbers", [p_num])
        if not isinstance(p_num, int) or not isinstance(p_nums, list):
            errors.append(f"{cid}: invalid page_number or page_numbers")

        # Content type
        ctype = chunk.get("content_type")
        if ctype not in ("recommendation", "supporting", "narrative", "section", "table"):
            errors.append(f"{cid}: invalid content_type '{ctype}'")

        # Traceability to contributing section segments
        doc_id = chunk.get("document_id")
        sec_num = chunk.get("section_number")
        sec_title = chunk.get("section_title")
        for page in p_nums:
            key = (doc_id, sec_num, sec_title, page)
            if key not in section_lookup:
                errors.append(
                    f"{cid}: page {page} cannot be traced to section_segments for section '{sec_title}'"
                )

    print(f"Chunks loaded   : {len(chunks)}")
    print(f"Segments loaded : {len(segments)}")
    print(f"Errors found    : {len(errors)}")
    print("-" * 80)

    if errors:
        print("\n❌ METADATA ERRORS:")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print("\n✅ All metadata fields and section traceability checks passed.")
        return True


def validate_embeddings(
    embeddings_path: Path | str | None = None,
    metadata_path: Path | str | None = None,
    chunks_path: Path | str | None = None,
) -> bool:
    """Verify vector shape, finite values, normalization, and ID alignment."""
    settings = get_settings()
    emb_path = Path(embeddings_path or settings.paths.embeddings_file)
    meta_path = Path(metadata_path or settings.paths.embedding_metadata_file)
    chk_path = Path(chunks_path or settings.paths.chunks_file)

    if not emb_path.exists() or not meta_path.exists() or not chk_path.exists():
        print(f"Error: Missing files for embedding validation.")
        return False

    metadata = load_json(meta_path)
    embeddings, emb_chunk_ids = load_npz_embeddings(emb_path)
    chunks = load_jsonl(chk_path)
    chunk_ids = [c["chunk_id"] for c in chunks]

    print("=" * 80)
    print("EMBEDDING INTEGRITY VALIDATION")
    print(f"Model Name         : {metadata.get('model_name')}")
    print(f"Embedding Shape    : {embeddings.shape}")
    print(f"Expected Dimension : {metadata.get('embedding_dimension')}")
    print(f"Expected Chunks    : {metadata.get('num_chunks')}")
    print("=" * 80)

    errors: list[str] = []

    if embeddings.shape[0] != len(chunks):
        errors.append(f"Embedding row count ({embeddings.shape[0]}) does not match chunk count ({len(chunks)}).")

    expected_dim = metadata.get("embedding_dimension", 1024)
    if embeddings.shape[1] != expected_dim:
        errors.append(f"Unexpected embedding dimension ({embeddings.shape[1]} vs expected {expected_dim}).")

    if not np.isfinite(embeddings).all():
        errors.append("Embeddings contain NaN or Inf values.")

    if emb_chunk_ids != chunk_ids:
        errors.append("Embedding chunk IDs do not strictly match chunks.jsonl ordering.")

    norms = np.linalg.norm(embeddings, axis=1)
    max_norm_err = float(np.max(np.abs(norms - 1.0)))
    print(f"Maximum Norm Error : {max_norm_err:.8e}")

    if max_norm_err > 1e-4:
        errors.append(f"Embeddings are not unit-normalized (max error: {max_norm_err}).")

    print(f"Errors Found       : {len(errors)}")
    print("-" * 80)

    if errors:
        print("\n❌ EMBEDDING ERRORS:")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print("\n✅ All vector shape, finite value, normalization, and ID alignment checks passed.")
        return True


def run_all_validations(settings: Settings | None = None) -> bool:
    """Run all validation suites."""
    settings = settings or get_settings()
    ok_chunks = validate_chunks(settings.paths.chunks_file)
    print()
    ok_meta = validate_metadata(
        chunks_path=settings.paths.chunks_file,
        segments_path=settings.paths.section_segments_file,
    )
    print()
    ok_emb = validate_embeddings(
        embeddings_path=settings.paths.embeddings_file,
        metadata_path=settings.paths.embedding_metadata_file,
        chunks_path=settings.paths.chunks_file,
    )
    print()
    print("=" * 80)
    all_passed = ok_chunks and ok_meta and ok_emb
    if all_passed:
        print("✅ ALL PRODUCTION ARTIFACT VALIDATIONS PASSED (100%)")
    else:
        print("❌ ONE OR MORE VALIDATION SUITES FAILED")
    print("=" * 80)
    return all_passed


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate medical-evidence-rag artifacts.")
    parser.add_argument("--chunks", action="store_true", help="Validate chunks structure")
    parser.add_argument("--metadata", action="store_true", help="Validate metadata traceability")
    parser.add_argument("--embeddings", action="store_true", help="Validate embeddings matrix")
    args = parser.parse_args()

    if args.chunks:
        sys.exit(0 if validate_chunks() else 1)
    elif args.metadata:
        sys.exit(0 if validate_metadata() else 1)
    elif args.embeddings:
        sys.exit(0 if validate_embeddings() else 1)
    else:
        sys.exit(0 if run_all_validations() else 1)


if __name__ == "__main__":
    main()
