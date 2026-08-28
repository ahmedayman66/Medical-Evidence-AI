"""
Official Day 2 Retrieval Benchmark Runner.

Evaluates 6 retrieval strategies on the 40-query clinical dataset:
  1. Dense (BGE-M3)
  2. Dense + Cross-Encoder
  3. Dense + Metadata-Aware Reranker
  4. Hybrid (Dense + BM25 V2 + RRF)
  5. Hybrid + Cross-Encoder
  6. Hybrid + Metadata-Aware Reranker (Winner)
"""

from __future__ import annotations

import io
import sys
import time
from pathlib import Path
from typing import Any

import torch
torch.set_num_threads(min(8, torch.get_num_threads() or 8))

if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )

# Ensure repository root is on sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from ai.configs.settings import Settings, get_settings

from ai.retrieval.hybrid_retriever import HybridRetriever
from ai.retrieval.reranker import CrossEncoderReranker, MetadataAwareReranker
from ai.evaluation import build_gt_map, evaluate_strategy_results
from ai.utils import load_json, save_json, setup_logger

logger = setup_logger("evaluate")


def run_evaluation(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or get_settings()

    print("=" * 100)
    print("DAY 2 FINAL RETRIEVAL EVALUATION — 6 STRATEGIES ON FROZEN CORPUS")
    print("=" * 100)

    evaluation = load_json(settings.paths.eval_file)
    in_scope = [q for q in evaluation if not q.get("out_of_scope", False)]
    out_scope = [q for q in evaluation if q.get("out_of_scope", False)]

    print(f"Chunks path     : {settings.paths.chunks_file}")
    print(f"Total queries   : {len(evaluation)} ({len(in_scope)} in-scope, {len(out_scope)} out-of-scope)")
    print(f"BM25 version    : V{settings.retrieval.bm25.version} (title_weight={settings.retrieval.bm25.title_weight})")
    print(f"Recommendation boost : +{settings.retrieval.reranker.recommendation_boost}")

    # Load HybridRetriever
    retriever = HybridRetriever(
        chunks_path=settings.paths.chunks_file,
        embeddings_path=settings.paths.embeddings_file,
        bm25_version=settings.retrieval.bm25.version,
        bm25_title_weight=settings.retrieval.bm25.title_weight,
    )
    chunks = retriever.chunks
    gt_map = build_gt_map(chunks, evaluation)

    all_results: dict[str, dict[str, Any]] = {}
    dense_top_k = settings.retrieval.dense.top_k
    bm25_top_k = settings.retrieval.bm25.top_k
    rrf_k = settings.retrieval.rrf.k
    hybrid_cand_k = settings.retrieval.rrf.candidate_top_k
    final_k = settings.retrieval.reranker.final_top_k

    # 1. Dense Only
    print("\n  [1/6] Dense only (BGE-M3)...")
    dense_data = []
    dense_lats = []
    dense_candidates = []
    for item in evaluation:
        t0 = time.perf_counter()
        top = retriever.dense_search(item["question"], top_k=final_k)
        ms = (time.perf_counter() - t0) * 1000.0
        dense_lats.append(ms)
        dense_data.append((item, top))
        cands = retriever.dense_search(item["question"], top_k=dense_top_k)
        dense_candidates.append((item, cands))
    all_results["dense"] = evaluate_strategy_results("Dense (BGE-M3)", dense_data, gt_map, dense_lats)

    # 4. Hybrid (No CE)
    print("  [4/6] Hybrid (Dense + BM25 V2 + RRF)...")
    hybrid_data = []
    hybrid_lats = []
    hybrid_candidates = []
    for item in evaluation:
        t0 = time.perf_counter()
        top = retriever.hybrid_search(
            item["question"],
            dense_top_k=dense_top_k,
            bm25_top_k=bm25_top_k,
            rrf_k=rrf_k,
            candidate_top_k=final_k,
        )
        ms = (time.perf_counter() - t0) * 1000.0
        hybrid_lats.append(ms)
        hybrid_data.append((item, top))
        cands = retriever.hybrid_search(
            item["question"],
            dense_top_k=dense_top_k,
            bm25_top_k=bm25_top_k,
            rrf_k=rrf_k,
            candidate_top_k=hybrid_cand_k,
        )
        hybrid_candidates.append((item, cands))
    all_results["hybrid"] = evaluate_strategy_results("Hybrid (Dense+BM25V2+RRF)", hybrid_data, gt_map, hybrid_lats)

    # Free dense retriever memory before loading cross-encoder
    import gc
    del retriever.model
    gc.collect()

    print("  Loading cross-encoder reranker...")
    ce_reranker = CrossEncoderReranker(model_name=settings.retrieval.reranker.model_name, metadata_aware=False)
    ma_reranker = MetadataAwareReranker(
        model_name=settings.retrieval.reranker.model_name,
        recommendation_boost=settings.retrieval.reranker.recommendation_boost,
        model=ce_reranker.model,
    )

    def prepare_candidates(cands: list[dict[str, Any]]) -> list[dict[str, Any]]:
        prepared = []
        for c in cands:
            item = dict(c)
            if "score" not in item:
                item["score"] = item.get("dense_score", item.get("rrf_score", 0.0))
            prepared.append(item)
        return prepared

    # 2 & 3: Dense + CE / MetadataAware
    print("  [2/6] Dense + Cross-Encoder...")
    queries_2 = [item["question"] for item, _ in dense_candidates]
    cand_lists_2 = [prepare_candidates(cands) for _, cands in dense_candidates]
    t0 = time.perf_counter()
    dense_ce_scores = ce_reranker.predict_batch(queries_2, cand_lists_2, batch_size=32)
    reranked_2 = ce_reranker.rerank_batch(queries_2, cand_lists_2, top_k=final_k, scores_list=dense_ce_scores)
    ce_per_query_2 = ((time.perf_counter() - t0) * 1000.0) / len(queries_2)
    dense_ce_data = [(item, top) for (item, _), top in zip(dense_candidates, reranked_2)]
    dense_ce_lats = [dl + ce_per_query_2 for dl in dense_lats]
    all_results["dense_ce"] = evaluate_strategy_results("Dense + CrossEncoder", dense_ce_data, gt_map, dense_ce_lats)

    print("  [3/6] Dense + Metadata-aware...")
    reranked_3 = ma_reranker.rerank_batch(queries_2, cand_lists_2, top_k=final_k, scores_list=dense_ce_scores)
    dense_ma_data = [(item, top) for (item, _), top in zip(dense_candidates, reranked_3)]
    all_results["dense_meta"] = evaluate_strategy_results("Dense + MetadataAware", dense_ma_data, gt_map, dense_ce_lats)

    # 5 & 6: Hybrid + CE / MetadataAware
    print("  [5/6] Hybrid + Cross-Encoder...")
    queries_5 = [item["question"] for item, _ in hybrid_candidates]
    cand_lists_5 = [prepare_candidates(cands) for _, cands in hybrid_candidates]
    t0 = time.perf_counter()
    hybrid_ce_scores = ce_reranker.predict_batch(queries_5, cand_lists_5, batch_size=32)
    reranked_5 = ce_reranker.rerank_batch(queries_5, cand_lists_5, top_k=final_k, scores_list=hybrid_ce_scores)
    ce_per_query_5 = ((time.perf_counter() - t0) * 1000.0) / len(queries_5)
    hybrid_ce_data = [(item, top) for (item, _), top in zip(hybrid_candidates, reranked_5)]
    hybrid_ce_lats = [hl + ce_per_query_5 for hl in hybrid_lats]
    all_results["hybrid_ce"] = evaluate_strategy_results("Hybrid + CrossEncoder", hybrid_ce_data, gt_map, hybrid_ce_lats)

    print("  [6/6] Hybrid + Metadata-aware...")
    reranked_6 = ma_reranker.rerank_batch(queries_5, cand_lists_5, top_k=final_k, scores_list=hybrid_ce_scores)
    hybrid_ma_data = [(item, top) for (item, _), top in zip(hybrid_candidates, reranked_6)]
    all_results["hybrid_meta"] = evaluate_strategy_results("Hybrid + MetadataAware", hybrid_ma_data, gt_map, hybrid_ce_lats)

    # Print Table
    print("\n" + "=" * 115)
    fmt = "{:<28s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>7s} | {:>8s}"
    print(fmt.format("Strategy", "EN P@3", "EN P@5", "AR P@3", "AR P@5", "EN MRR", "AR MRR", "EN Rec", "AR Rec", "Final", "Lat(ms)"))
    print("-" * 115)
    for k, s in all_results.items():
        print(fmt.format(
            s["strategy"][:28],
            f"{s['english']['p_at_3']:.4f}",
            f"{s['english']['p_at_5']:.4f}",
            f"{s['arabic']['p_at_3']:.4f}",
            f"{s['arabic']['p_at_5']:.4f}",
            f"{s['english']['mrr']:.4f}",
            f"{s['arabic']['mrr']:.4f}",
            f"{s['english']['recall_at_5']:.4f}",
            f"{s['arabic']['recall_at_5']:.4f}",
            f"{s['final_score']:.4f}",
            f"{s.get('avg_latency_ms', 0):.1f}",
        ))
    print("=" * 115)

    report = {
        "version": "day2_final_frozen",
        "corpus": str(settings.paths.chunks_file),
        "chunk_count": len(chunks),
        "strategies": all_results,
    }
    report_path = settings.paths.reports_dir / "day2_final_evaluation.json"
    save_json(report, report_path)
    print(f"\nSaved report to {report_path}")
    return report


def main() -> None:
    run_evaluation()


if __name__ == "__main__":
    main()
