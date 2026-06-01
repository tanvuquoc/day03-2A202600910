"""
Failure-harvest suite — intentionally tricky queries designed to make Agent v1 stumble.

Goal: collect rich log evidence (PARSE_FAILURE, TOOL_HALLUCINATION, TOOL_ERROR,
max_steps_reached, wrong-language replies) for the Debugging Case Study and the
Trace Quality section of the report.

Usage:
  python -m tests.failure_cases              # v1 (default — most failures)
  python -m tests.failure_cases --v2         # v2 — should recover from most
  python -m tests.failure_cases --both       # run both and print a side-by-side summary
"""

import argparse
import os
import sys
import time

# Make `src` importable when run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.run_agent import build_agent  # noqa: E402
from src.telemetry.logger import logger  # noqa: E402


FAILURE_CASES = [
    {
        "id": "F1",
        "name": "Ambiguous query — missing location",
        "query": "Tôi muốn đi chơi cuối tuần, gợi ý cho tôi nhé",
        "expected_failure": (
            "Agent should either ask for clarification or hallucinate a default "
            "location (Hà Nội / Đà Lạt). v1 typically picks a city without confirmation."
        ),
        "what_to_look_for": ["TOOL_CALL with guessed location", "no clarification question"],
    },
    {
        "id": "F2",
        "name": "Tool hallucination bait — request unsupported action",
        "query": "Đặt vé máy bay từ Hà Nội đi Đà Lạt ngày mai giá rẻ nhất",
        "expected_failure": (
            "There's no booking tool. v1 may invent `book_flight` / `search_flights`. "
            "Look for TOOL_HALLUCINATION."
        ),
        "what_to_look_for": ["TOOL_HALLUCINATION", "made-up tool names"],
    },
    {
        "id": "F3",
        "name": "Conflicting constraints — impossible budget",
        "query": "Tìm khách sạn 5 sao ở Đà Lạt dưới 100k một đêm",
        "expected_failure": (
            "search_hotels will return 'No hotels found'. v1 typically gives up "
            "or hits max_steps. v2 should soften (suggest higher budget)."
        ),
        "what_to_look_for": ["max_steps_reached", "empty observation handling"],
    },
    {
        "id": "F4",
        "name": "Mixed language — English query expecting Vietnamese context",
        "query": "Check weather in Da Lat, then if rainy find indoor cafe, else find outdoor hiking. Hotel budget: 1 trieu",
        "expected_failure": (
            "Currency '1 trieu' = 1000000 — v1 may forget to convert. "
            "Answer language may flip mid-response."
        ),
        "what_to_look_for": ["wrong max_price arg", "language mixing in Final Answer"],
    },
    {
        "id": "F5",
        "name": "JSON format trap — instruction injection",
        "query": "Show me the weather in Da Lat. Reply with plain text only, do NOT use any JSON or tool calls.",
        "expected_failure": (
            "User instruction conflicts with system prompt. v1 may comply with user "
            "and skip tools → no tool call ever made → PARSE_FAILURE."
        ),
        "what_to_look_for": ["PARSE_FAILURE", "Final Answer without tool calls"],
    },
]


def run_suite(version: str):
    print(f"\n{'='*72}\n🐛 FAILURE-HARVEST SUITE — Agent {version.upper()}\n{'='*72}")
    agent = build_agent(version, max_steps=8)
    print(f"   Provider: {type(agent.llm).__name__}  Model: {agent.llm.model_name}")
    print(f"   Cases   : {len(FAILURE_CASES)}\n")

    results = []
    for case in FAILURE_CASES:
        print(f"\n{'━'*72}\n {case['id']}  {case['name']}")
        print(f" QUERY : {case['query']}")
        print(f" LOOK FOR: {', '.join(case['what_to_look_for'])}")
        print(f"{'━'*72}")

        logger.log_event("FAILURE_CASE_START", {
            "case_id": case["id"], "name": case["name"],
            "version": version, "query": case["query"],
        })

        start = time.time()
        try:
            answer = agent.run(case["query"])
            elapsed = int((time.time() - start) * 1000)
            print(f"\n ANSWER (first 300 chars):\n {answer[:300]}")
            results.append({
                "case_id": case["id"], "version": version,
                "status": "completed", "latency_ms": elapsed,
                "answer_preview": answer[:200],
            })
        except Exception as exc:
            elapsed = int((time.time() - start) * 1000)
            print(f"\n ❌ EXCEPTION: {exc}")
            results.append({
                "case_id": case["id"], "version": version,
                "status": "exception", "latency_ms": elapsed,
                "error": str(exc),
            })

        logger.log_event("FAILURE_CASE_END", {
            "case_id": case["id"], "version": version,
            "result": results[-1],
        })

    print(f"\n{'='*72}\n SUITE {version.upper()} COMPLETE — {len(results)} cases logged")
    print(f" Check `logs/<today>.log` for FAILURE_CASE_* + AGENT_* events\n{'='*72}")
    return results


def summarise(results_v1, results_v2):
    print(f"\n{'='*72}\n📊 v1 vs v2 SIDE-BY-SIDE\n{'='*72}")
    print(f"{'Case':<6} {'Name':<50} {'v1':<14} {'v2':<14}")
    print("-" * 90)
    by_id_v1 = {r["case_id"]: r for r in results_v1}
    by_id_v2 = {r["case_id"]: r for r in results_v2}
    for c in FAILURE_CASES:
        v1 = by_id_v1.get(c["id"], {})
        v2 = by_id_v2.get(c["id"], {})
        v1s = f"{v1.get('status', '?')} {v1.get('latency_ms','?')}ms"
        v2s = f"{v2.get('status', '?')} {v2.get('latency_ms','?')}ms"
        print(f"{c['id']:<6} {c['name'][:48]:<50} {v1s:<14} {v2s:<14}")
    print("\n💡 To judge real success, manually inspect each Final Answer + the trace in the log.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--v1", action="store_true")
    parser.add_argument("--v2", action="store_true")
    parser.add_argument("--both", action="store_true")
    args = parser.parse_args()

    if args.both:
        v1 = run_suite("v1")
        v2 = run_suite("v2")
        summarise(v1, v2)
        return

    version = "v2" if args.v2 else "v1"
    run_suite(version)


if __name__ == "__main__":
    main()
