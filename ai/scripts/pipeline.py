"""
Canonical CLI Entrypoint for medical-evidence-rag.

Commands:
  status             Check status and presence of all data artifacts
  ingest             Extract pages and segment logical sections from raw PDFs
  build-chunks       Construct section-aware chunks using frozen parameters
  build-embeddings   Generate normalized BGE-M3 vector embeddings
  validate           Run comprehensive validation on chunks, metadata, and embeddings
  evaluate           Run retrieval benchmark against the 40-query clinical dataset
  retrieve           Execute frozen retrieval pipeline for a query
  all                Run complete pipeline end-to-end (ingest -> chunks -> embeddings -> validate)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure repository root is on sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from ai.configs.settings import Settings, get_settings

from ai.ingestion.pipeline import extract_pages, detect_sections, build_chunks, run_ingestion
from ai.embeddings import build_embeddings_from_chunks
from ai.retrieval.service import EvidenceRetriever
from ai.utils import setup_logger

logger = setup_logger("pipeline_cli")


def cmd_status(settings: Settings) -> int:
    """Check and display artifact readiness status."""
    print("=" * 80)
    print("MEDICAL EVIDENCE RAG — PIPELINE STATUS")
    print("=" * 80)

    artifacts = [
        ("Raw NICE PDF", settings.paths.raw_dir / "nice_ng136.pdf"),
        ("Raw WHO PDF", settings.paths.raw_dir / "who_hypertension.pdf"),
        ("Pages JSONL", settings.paths.pages_file),
        ("Page Inventory CSV", settings.paths.page_inventory_file),
        ("Section Segments JSONL", settings.paths.section_segments_file),
        ("Official Chunks JSONL", settings.paths.chunks_file),
        ("Final Embeddings NPZ", settings.paths.embeddings_file),
        ("Embedding Metadata JSON", settings.paths.embedding_metadata_file),
        ("Evaluation Dataset", settings.paths.eval_file),
    ]

    all_ready = True
    for name, path in artifacts:
        if path.exists():
            size_kb = path.stat().st_size / 1024.0
            print(f"  [OK]  {name:<26s}: {path.name:<32s} ({size_kb:7.1f} KB)")
        else:
            print(f"  [MISSING] {name:<22s}: {path.name}")
            all_ready = False

    print("-" * 80)
    if all_ready:
        print("  STATUS: ALL ARTIFACTS PRESENT AND READY FOR RETRIEVAL / DAY 3")
    else:
        print("  STATUS: SOME ARTIFACTS MISSING — RUN 'python -m scripts.pipeline all'")
    print("=" * 80)
    return 0 if all_ready else 1


def cmd_ingest(settings: Settings) -> int:
    """Extract pages and detect sections."""
    logger.info("Executing Ingestion Stage...")
    extract_pages(
        raw_dir=settings.paths.raw_dir,
        pages_output=settings.paths.pages_file,
        inventory_output=settings.paths.page_inventory_file,
    )
    detect_sections(
        pages_input=settings.paths.pages_file,
        page_scope_path=settings.ingestion.page_scope_config,
        segments_output=settings.paths.section_segments_file,
    )
    return 0


def cmd_build_chunks(settings: Settings) -> int:
    """Build section-aware chunks."""
    logger.info("Executing Chunk Construction Stage...")
    build_chunks(
        segments_input=settings.paths.section_segments_file,
        scope_config_path=settings.ingestion.scope_config,
        chunks_output=settings.paths.chunks_file,
    )
    return 0


def cmd_build_embeddings(settings: Settings) -> int:
    """Build BGE-M3 embeddings."""
    logger.info("Executing Embedding Build Stage...")
    build_embeddings_from_chunks(
        chunks_path=settings.paths.chunks_file,
        output_path=settings.paths.embeddings_file,
        metadata_path=settings.paths.embedding_metadata_file,
        model_name=settings.embeddings.model_name,
        batch_size=settings.embeddings.batch_size,
    )
    return 0


def cmd_validate(settings: Settings) -> int:
    """Run all validation suites."""
    from scripts.validate import run_all_validations
    return 0 if run_all_validations(settings) else 1


def cmd_evaluate(settings: Settings) -> int:
    """Run retrieval evaluation."""
    from scripts.evaluate import run_evaluation
    run_evaluation(settings)
    return 0


def cmd_retrieve(settings: Settings, query: str, top_k: int = 5) -> int:
    """Run frozen retrieval pipeline for a single query."""
    if not query or not query.strip():
        print("Error: --query argument is required.")
        return 1

    print("=" * 100)
    print(f"CLINICAL EVIDENCE RETRIEVAL")
    print(f"QUERY : {query}")
    print(f"TOP-K : {top_k}")
    print("=" * 100)

    retriever = EvidenceRetriever(settings=settings)
    evidence = retriever.retrieve(query=query, top_k=top_k)

    for ev in evidence:
        print()
        print("-" * 100)
        print(f"RANK        : {ev.rank}")
        print(f"SCORE       : {ev.score:.4f} (Dense: {ev.dense_score:.4f} | Prior Boost: +{ev.meta_boost or 0.0:.2f})")
        print(f"CHUNK ID    : {ev.chunk_id}")
        print(f"DOCUMENT    : {ev.document_name} ({ev.organization})")
        print(f"SECTION     : {ev.section_number or 'Special'} — {ev.section_title}")
        print(f"PAGES       : {ev.page_numbers} (Primary: p.{ev.page_number})")
        print(f"RECS        : {ev.recommendation_ids or 'None'}")
        print(f"TYPE        : {ev.content_type}")
        print(f"SOURCE URL  : {ev.source_url}")
        print()
        print("TEXT:")
        print(ev.text)

    print()
    print("=" * 100)
    return 0


def cmd_all(settings: Settings) -> int:
    """Run end-to-end pipeline from raw PDFs to validation."""
    logger.info("Executing End-to-End Pipeline...")
    run_ingestion(settings)
    cmd_build_embeddings(settings)
    return cmd_validate(settings)


def cmd_api_smoke(settings: Settings) -> int:
    """Run Day 5 End-to-End API Smoke Test."""
    from scripts.smoke_api import main as smoke_main
    return smoke_main()


def main() -> None:
    settings = get_settings()

    parser = argparse.ArgumentParser(
        description="medical-evidence-rag — Canonical Pipeline CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available pipeline commands")

    # status
    subparsers.add_parser("status", help="Display artifact presence and system readiness")

    # ingest
    subparsers.add_parser("ingest", help="Extract PDF pages and segment logical sections")

    # build-chunks
    subparsers.add_parser("build-chunks", help="Construct section-aware chunks from segments")

    # build-embeddings
    subparsers.add_parser("build-embeddings", help="Encode chunks into BGE-M3 embeddings")

    # validate
    subparsers.add_parser("validate", help="Validate chunks, metadata, and embeddings")

    # evaluate
    subparsers.add_parser("evaluate", help="Run Day 2 retrieval benchmark")

    # retrieve
    ret_parser = subparsers.add_parser("retrieve", help="Retrieve evidence for a clinical query")
    ret_parser.add_argument("--query", "-q", type=str, required=True, help="Clinical query (English or Arabic)")
    ret_parser.add_argument("--top-k", "-k", type=int, default=5, help="Number of evidence chunks to retrieve (default: 5)")

    # api-smoke
    subparsers.add_parser("api-smoke", help="Run Day 5 End-to-End API Smoke Test across core clinical queries")

    # all
    subparsers.add_parser("all", help="Run full pipeline: ingest -> chunks -> embeddings -> validate")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "status":
        sys.exit(cmd_status(settings))
    elif args.command == "ingest":
        sys.exit(cmd_ingest(settings))
    elif args.command == "build-chunks":
        sys.exit(cmd_build_chunks(settings))
    elif args.command == "build-embeddings":
        sys.exit(cmd_build_embeddings(settings))
    elif args.command == "validate":
        sys.exit(cmd_validate(settings))
    elif args.command == "evaluate":
        sys.exit(cmd_evaluate(settings))
    elif args.command == "retrieve":
        sys.exit(cmd_retrieve(settings, query=args.query, top_k=args.top_k))
    elif args.command == "api-smoke":
        sys.exit(cmd_api_smoke(settings))
    elif args.command == "all":
        sys.exit(cmd_all(settings))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
