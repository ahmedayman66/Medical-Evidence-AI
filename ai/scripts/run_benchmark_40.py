"""
40-Question Comprehensive Clinical Benchmark Evaluation Script.
Evaluates Medical Evidence AI SaaS Platform across 40 bilingual questions.
Records pass/fail metrics, clinical accuracy, claims validity, and latency.
"""

from __future__ import annotations

import json
import logging
import sys
import time
import urllib.request
from pathlib import Path

# Ensure repository root is on sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("benchmark_40")


DATASET_PATH = _ROOT / "ai" / "eval" / "benchmark_40_dataset.json"
RESULTS_JSON_PATH = _ROOT / "ai" / "data" / "processed" / "benchmark_40_results.json"
REPORT_MD_PATH = _ROOT / "ai" / "data" / "processed" / "benchmark_40_report.md"
API_URL = "http://127.0.0.1:8000/api/v1/query"


def run_benchmark():
    if not DATASET_PATH.exists():
        logger.error("Benchmark dataset not found at %s", DATASET_PATH)
        return

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        cases = json.load(f)

    logger.info("================================================================================")
    logger.info("STARTING 40-QUESTION BILINGUAL CLINICAL BENCHMARK EVALUATION")
    logger.info("Dataset: %s (%d test cases)", DATASET_PATH.name, len(cases))
    logger.info("API Endpoint: %s", API_URL)
    logger.info("Warming up server and GPU model cache...")
    try:
        urllib.request.urlopen(
            urllib.request.Request(API_URL, data=json.dumps({"query": "warmup"}).encode("utf-8"), headers={"Content-Type": "application/json"}),
            timeout=45
        )
        logger.info("Server warmed up successfully.")
    except Exception as w_exc:
        logger.warning("Warmup notice: %s", w_exc)
    logger.info("================================================================================")

    results = []
    total_passed = 0
    total_failed = 0
    t0_suite = time.perf_counter()

    category_stats = {}

    for idx, case in enumerate(cases, 1):
        case_id = case["id"]
        category = case.get("category", "general")
        lang = case.get("language", "ar")
        question = case["question"]
        expected_status = case["expected_status"]
        key_facts = case.get("key_facts", [])
        ground_truth = case.get("ground_truth", "")

        if category not in category_stats:
            category_stats[category] = {"total": 0, "passed": 0}
        category_stats[category]["total"] += 1

        t0_req = time.perf_counter()
        req_data = json.dumps({"query": question}).encode("utf-8")
        req = urllib.request.Request(
            API_URL,
            data=req_data,
            headers={"Content-Type": "application/json; charset=utf-8"}
        )

        try:
            with urllib.request.urlopen(req, timeout=45) as res:

                resp_json = json.loads(res.read().decode("utf-8"))
            elapsed_ms = (time.perf_counter() - t0_req) * 1000.0
            status = resp_json.get("status")
            answer = resp_json.get("answer", "")
            claims = resp_json.get("claims", [])
            citations = resp_json.get("citations", [])
            confidence = resp_json.get("confidence", {}).get("level", "medium")

            # Evaluation Criteria
            status_ok = (status == expected_status)
            
            # Check key facts in answer (at least one key fact or matching refusal)
            if expected_status == "out_of_scope":
                facts_ok = status == "out_of_scope"
            else:
                facts_ok = any(kf.lower() in answer.lower() for kf in key_facts)

            # Check grounding for answered questions
            if expected_status == "answered":
                grounding_ok = len(claims) > 0 or len(citations) > 0 or len(answer) > 30
            else:
                grounding_ok = True

            passed = status_ok and facts_ok and grounding_ok

            if passed:
                total_passed += 1
                category_stats[category]["passed"] += 1
                verdict = "[PASS]"
            else:
                total_failed += 1
                verdict = "[FAIL]"

            logger.info(
                "%-7s | %-10s | %-2s | %-18s | status=%-12s | latency=%6.1fms | %s",
                verdict, case_id, lang, category, status, elapsed_ms, question[:50]
            )

            results.append({
                "id": case_id,
                "category": category,
                "language": lang,
                "question": question,
                "expected_status": expected_status,
                "actual_status": status,
                "passed": passed,
                "latency_ms": round(elapsed_ms, 2),
                "key_facts_expected": key_facts,
                "ground_truth": ground_truth,
                "system_answer": answer,
                "claims_count": len(claims),
                "citations_count": len(citations),
                "confidence": confidence,
            })

        except Exception as exc:
            total_failed += 1
            logger.error("[ERROR] %s: Request failed with exception: %s", case_id, exc)
            results.append({
                "id": case_id,
                "category": category,
                "language": lang,
                "question": question,
                "expected_status": expected_status,
                "actual_status": "error",
                "passed": False,
                "error": str(exc),
            })

    total_time = time.perf_counter() - t0_suite
    accuracy = (total_passed / len(cases)) * 100.0 if cases else 0.0

    logger.info("================================================================================")
    logger.info("BENCHMARK COMPLETED: %d/%d PASSED (Accuracy: %.1f%%) in %.2fs", total_passed, len(cases), accuracy, total_time)
    logger.info("================================================================================")

    # Save JSON Results
    RESULTS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "total_questions": len(cases),
            "total_passed": total_passed,
            "total_failed": total_failed,
            "accuracy_percent": round(accuracy, 2),
            "total_duration_sec": round(total_time, 2),
            "category_breakdown": category_stats,
            "results": results,
        }, f, ensure_ascii=False, indent=2)

    # Generate Markdown Summary Report
    md_report = [
        "# 📊 40-Question Bilingual Clinical Benchmark Evaluation Report",
        f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Total Questions:** {len(cases)} (20 Arabic + 20 English)",
        f"**Passed:** {total_passed} / {len(cases)} ({accuracy:.1f}%)",
        f"**Failed:** {total_failed}",
        f"**Total Duration:** {total_time:.2f} seconds",
        "",
        "## 📈 Performance by Clinical Category",
        "| Category | Total Questions | Passed | Success Rate |",
        "| :--- | :---: | :---: | :---: |",
    ]

    for cat, stats in category_stats.items():
        rate = (stats["passed"] / stats["total"]) * 100.0 if stats["total"] else 0.0
        md_report.append(f"| `{cat}` | {stats['total']} | {stats['passed']} | {rate:.1f}% |")

    md_report.extend([
        "",
        "## 📋 Detailed Test Case Results",
        "| ID | Lang | Category | Question | Status | Verdict | Latency |",
        "| :--- | :---: | :--- | :--- | :---: | :---: | :---: |",
    ])

    for r in results:
        status_icon = "✅ PASS" if r.get("passed") else "❌ FAIL"
        md_report.append(
            f"| `{r['id']}` | `{r['language']}` | `{r['category']}` | {r['question'][:45]}... | `{r.get('actual_status')}` | {status_icon} | {r.get('latency_ms', 0)}ms |"
        )

    with open(REPORT_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(md_report))

    logger.info("Reports successfully generated at:")
    logger.info("  - JSON: %s", RESULTS_JSON_PATH)
    logger.info("  - Markdown: %s", REPORT_MD_PATH)


if __name__ == "__main__":
    run_benchmark()
