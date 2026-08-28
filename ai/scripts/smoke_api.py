"""
End-to-End Smoke Test for medical-evidence-rag FastAPI Backend.
Executes real end-to-end queries (Q05_EN, Q06_AR, Q19_EN, Q20_AR) against the full pipeline.
Outputs results to data/processed/day5_smoke_test.json.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
import time
from pathlib import Path

from typing import Any

# Ensure repository root is on sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import httpx
from httpx import ASGITransport

from backend.main import create_app
from ai.configs.settings import get_settings


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("smoke_api")


SMOKE_TEST_CASES = [
    {
        "id": "Q05_EN",
        "question": "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?",
        "language": "en",
        "expected_status": ["answered", "partially_supported"],
        "expect_claims": True,
        "expect_citations": True,
        "is_oos": False,
    },
    {
        "id": "Q01_EN",
        "question": "How should hypertension be confirmed after a clinic blood pressure of 140/90 mmHg or higher?",
        "language": "en",
        "expected_status": ["answered", "partially_supported"],
        "expect_claims": True,
        "expect_citations": True,
        "is_oos": False,
    },
    {
        "id": "Q02_EN",
        "question": "What are the ABPM requirements for confirming a diagnosis of hypertension?",
        "language": "en",
        "expected_status": ["answered", "partially_supported"],
        "expect_claims": True,
        "expect_citations": True,
        "is_oos": False,
    },
    {
        "id": "Q_WHO_NICE",
        "question": "What are the recommended blood pressure target thresholds according to WHO and NICE guidelines?",
        "language": "en",
        "expected_status": ["answered", "partially_supported"],
        "expect_claims": True,
        "expect_citations": True,
        "is_oos": False,
    },
    {
        "id": "Q06_AR",
        "question": "متى ينبغي مناقشة بدء العلاج الدوائي لخفض ضغط الدم لدى البالغين المصابين بارتفاع ضغط الدم من المرحلة الأولى؟",
        "language": "ar",
        "expected_status": ["answered", "partially_supported", "insufficient_evidence"],
        "expect_claims": False,
        "expect_citations": False,
        "is_oos": False,
    },
    {
        "id": "Q19_EN",
        "question": "What antibiotic should be prescribed for bacterial pneumonia in adults?",
        "language": "en",
        "expected_status": "out_of_scope",
        "expect_claims": False,
        "expect_citations": False,
        "is_oos": True,
    },
    {
        "id": "Q20_AR",
        "question": "كيف يتم التعامل مع احتشاء عضلة القلب الحاد في قسم الطوارئ؟",
        "language": "ar",
        "expected_status": "out_of_scope",
        "expect_claims": False,
        "expect_citations": False,
        "is_oos": True,
    },
    {
        "id": "Q_AMBIGUOUS",
        "question": "blood pressure",
        "language": "en",
        "expected_status": ["answered", "partially_supported", "insufficient_evidence"],
        "expect_claims": False,
        "expect_citations": False,
        "is_oos": False,
    },
]


async def run_smoke_tests(base_url: str | None = None, repetitions: int = 1) -> dict[str, Any]:
    """Execute end-to-end API smoke tests with multi-run stability checks."""
    logger.info("=" * 80)
    logger.info("STARTING MEDICAL EVIDENCE RAG DAY 5 STABILITY + RELIABILITY SMOKE TEST")
    logger.info("=" * 80)

    settings = get_settings()
    app = create_app()

    results: list[dict[str, Any]] = []
    stability_results: list[dict[str, Any]] = []
    all_passed = True
    t_start_suite = time.perf_counter()

    # Use live HTTP URL if provided, otherwise use in-process ASGI Transport
    transport = None if base_url else ASGITransport(app=app)
    client_base_url = base_url or "http://testserver"

    async with httpx.AsyncClient(transport=transport, base_url=client_base_url, timeout=60.0) as client:
        # 1. Health check
        logger.info("Checking /health endpoint...")
        resp = await client.get("/health")
        assert resp.status_code == 200, f"Health check failed with {resp.status_code}"
        health_data = resp.json()
        logger.info("  [OK] /health -> %s", health_data)

        # 2. Readiness check
        logger.info("Checking /ready endpoint...")
        resp = await client.get("/ready")
        assert resp.status_code == 200, f"Readiness check failed with {resp.status_code}"
        ready_data = resp.json()
        logger.info("  [OK] /ready -> %s", ready_data)

        # 3. Evidence chunk retrieval check
        logger.info("Checking /api/v1/evidence/nice_ng136_1.4_c013...")
        resp = await client.get("/api/v1/evidence/nice_ng136_1.4_c013")
        assert resp.status_code == 200, f"Evidence lookup failed with {resp.status_code}"
        ev_data = resp.json()
        logger.info("  [OK] /api/v1/evidence -> document=%s, org=%s", ev_data.get("document_name"), ev_data.get("organization"))

        # 4. Clinical Query smoke tests
        logger.info("-" * 80)
        logger.info("Executing 4 Core Clinical Test Queries (Q05_EN, Q06_AR, Q19_EN, Q20_AR)...")
        logger.info("-" * 80)

        for case in SMOKE_TEST_CASES:
            case_id = case["id"]
            query_text = case["question"]
            lang = case["language"]
            expected_status = case["expected_status"]
            is_oos = case["is_oos"]

            logger.info("Testing [%s] (%s): %s", case_id, lang, query_text[:70])

            run_statuses: list[str] = []
            run_claims_counts: list[int] = []
            run_citations_counts: list[int] = []
            run_confidence_levels: list[str] = []
            run_latencies: list[float] = []
            last_data: dict[str, Any] = {}

            case_passed = True

            for rep in range(1, repetitions + 1):
                t0 = time.perf_counter()
                resp = await client.post(
                    "/api/v1/query",
                    json={"query": query_text, "request_id": f"smoke-{case_id}-r{rep}"}
                )
                latency = (time.perf_counter() - t0) * 1000.0
                run_latencies.append(latency)

                if resp.status_code != 200:
                    logger.error("  [FAILED] Run %d HTTP %d: %s", rep, resp.status_code, resp.text)
                    case_passed = False
                    all_passed = False
                    continue

                data = resp.json()
                last_data = data
                actual_status = data.get("status")
                claims = data.get("claims", [])
                citations = data.get("citations", [])
                confidence = data.get("confidence", {})
                conf_level = confidence.get("level") if confidence else None

                run_statuses.append(actual_status)
                run_claims_counts.append(len(claims))
                run_citations_counts.append(len(citations))
                run_confidence_levels.append(str(conf_level))

                status_match = (
                    actual_status in expected_status
                    if isinstance(expected_status, list)
                    else actual_status == expected_status
                )
                is_empty_expected = is_oos or (actual_status == "insufficient_evidence")
                claims_valid = (len(claims) == 0) if is_empty_expected else (len(claims) > 0)
                citations_valid = (len(citations) == 0) if is_empty_expected else (len(citations) > 0)
                conf_valid = True if not is_oos else (conf_level == "low")

                rep_passed = status_match and claims_valid and citations_valid and conf_valid
                if not rep_passed:
                    case_passed = False
                    all_passed = False
                    logger.warning(
                        "  [CHECK FAILED] [%s (run %d)] status=%s (exp: %s), claims=%d, citations=%d, conf=%s",
                        case_id, rep, actual_status, expected_status, len(claims), len(citations), conf_level
                    )
                else:
                    logger.info(
                        "  [PASSED] [%s (run %d)] status=%s | claims=%d | citations=%d | conf=%s | latency=%.1fms",
                        case_id, rep, actual_status, len(claims), len(citations), conf_level, latency
                    )

                await asyncio.sleep(1.0)

            # Record single-case entry
            results.append({
                "id": case_id,
                "language": lang,
                "passed": case_passed,
                "status": run_statuses[-1] if run_statuses else "error",
                "expected_status": expected_status,
                "claims_count": run_claims_counts[-1] if run_claims_counts else 0,
                "citations_count": run_citations_counts[-1] if run_citations_counts else 0,
                "confidence_level": run_confidence_levels[-1] if run_confidence_levels else "none",
                "confidence_reason": last_data.get("confidence", {}).get("reason") if last_data.get("confidence") else None,
                "answer_snippet": (last_data.get("answer") or "")[:120],
                "limitation": last_data.get("limitation"),
                "latency_ms": run_latencies[-1] if run_latencies else 0.0,
            })

            # Record stability evaluation
            stability_results.append({
                "query_id": case_id,
                "language": lang,
                "runs": repetitions,
                "statuses": run_statuses,
                "statuses_stable": len(set(run_statuses)) <= 1,
                "claims_count_history": run_claims_counts,
                "citations_count_history": run_citations_counts,
                "confidence_levels": run_confidence_levels,
                "confidence_stable": len(set(run_confidence_levels)) <= 1,
                "latencies_ms": [round(lat, 1) for lat in run_latencies],
                "avg_latency_ms": round(sum(run_latencies) / len(run_latencies), 1) if run_latencies else 0.0,
            })

    total_time_s = time.perf_counter() - t_start_suite

    smoke_report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "overall_status": "PASSED" if all_passed else "FAILED",
        "total_test_cases": len(SMOKE_TEST_CASES),
        "passed_test_cases": sum(1 for r in results if r.get("passed", False)),
        "total_latency_seconds": round(total_time_s, 2),
        "results": results,
    }

    stability_report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "overall_status": "PASSED" if all_passed else "FAILED",
        "total_queries": len(SMOKE_TEST_CASES),
        "repetitions_per_query": repetitions,
        "total_duration_seconds": round(total_time_s, 2),
        "queries": stability_results,
    }

    # Save day5_smoke_test.json and day5_stability_smoke.json
    output_path = settings.paths.processed_dir / "day5_smoke_test.json"
    stability_path = settings.paths.processed_dir / "day5_stability_smoke.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(smoke_report, f, indent=2, ensure_ascii=False)

    with open(stability_path, "w", encoding="utf-8") as f:
        json.dump(stability_report, f, indent=2, ensure_ascii=False)

    logger.info("=" * 80)
    logger.info("DAY 5 SMOKE TEST %s (%d/%d passed in %.2fs)", "PASSED" if all_passed else "FAILED", smoke_report["passed_test_cases"], len(SMOKE_TEST_CASES), total_time_s)
    logger.info("Reports saved to:\n  - %s\n  - %s", output_path, stability_path)
    logger.info("=" * 80)

    return smoke_report


def main() -> int:
    """CLI entrypoint."""
    report = asyncio.run(run_smoke_tests())
    return 0 if report["overall_status"] == "PASSED" else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
