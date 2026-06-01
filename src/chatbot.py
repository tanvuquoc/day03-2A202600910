"""
Chatbot baseline (Phase 2 of the lab).
Plain LLM call. No tools, no retrieval, no real-time data.
Used to show how badly a "smart" model fails on multi-step travel-planning queries.
"""

import os
import sys
import time
from typing import Optional

from dotenv import load_dotenv

from src.core.openai_provider import OpenAIProvider
from src.telemetry.logger import logger

SYSTEM_PROMPT = (
    "You are a travel planning assistant (Trợ lý Du lịch).\n"
    "You help users plan trips: weather, hotels, activities in Vietnam.\n"
    "IMPORTANT: You do NOT have access to any tools, APIs, or real-time data.\n"
    "You can only answer from your training knowledge.\n"
    "If asked about real-time info (current weather, hotel prices, availability), "
    "say clearly that you cannot access real-time data.\n"
    "Reply in the same language as the user."
)


def _make_provider() -> OpenAIProvider:
    load_dotenv()
    return OpenAIProvider(model_name=os.getenv("DEFAULT_MODEL", "gpt-4o-mini"))


def run_chatbot_baseline(user_input: Optional[str] = None, interactive: bool = True) -> str:
    provider = _make_provider()

    if interactive and not user_input:
        print("🤖 Chatbot Baseline (no tools) — type your request below.")
        user_input = input("\n🧑 You: ").strip()
    if not user_input:
        return ""

    logger.log_event("CHATBOT_START", {
        "input": user_input,
        "model": provider.model_name,
        "mode": "baseline_no_tools",
    })

    start = time.time()
    result = provider.generate(prompt=user_input, system_prompt=SYSTEM_PROMPT)
    latency_ms = int((time.time() - start) * 1000)
    answer = result["content"]
    usage = result.get("usage", {})

    logger.log_event("CHATBOT_END", {
        "status": "success",
        "latency_ms": latency_ms,
        "tokens": usage,
    })

    if interactive:
        print(f"\n{'='*60}\n💬 Chatbot Answer:\n{'='*60}\n{answer}")
        print(f"\n📊 {latency_ms} ms | {usage.get('total_tokens', 'n/a')} tokens")

    return answer


_TEST_CASES = [
    {
        "name": "Simple cultural query",
        "input": "Đà Lạt có gì đẹp?",
        "expected": "General knowledge answer about Da Lat attractions.",
    },
    {
        "name": "Real-time weather (should admit limitation)",
        "input": "Thời tiết Đà Lạt cuối tuần này thế nào?",
        "expected": "Should clearly say it cannot fetch real-time weather.",
    },
    {
        "name": "Multi-step branching (THE KEY TEST)",
        "input": (
            "Tôi định đi Đà Lạt vào cuối tuần này. Kiểm tra xem thời tiết thế nào nhé. "
            "Nếu trời không mưa, hãy tìm cho tôi một khách sạn dưới 500k và 2 địa điểm "
            "đi dạo ngoài trời. Nếu trời mưa, hãy gợi ý quán cafe đẹp."
        ),
        "expected": "Cannot really branch without tools — should give generic advice and admit no real data.",
    },
    {
        "name": "Concrete hotel search",
        "input": "Tìm khách sạn ở Đà Lạt dưới 500k một đêm",
        "expected": "Cannot search real inventory — generic recommendation only.",
    },
]


def run_chatbot_tests():
    print(f"\n{'='*70}\n🧪 CHATBOT BASELINE TEST SUITE\n{'='*70}")
    results = []
    for i, tc in enumerate(_TEST_CASES, 1):
        print(f"\n{'─'*70}\n📋 Test {i}/{len(_TEST_CASES)}: {tc['name']}")
        print(f"📝 Input: {tc['input'][:80]}...")
        print(f"🎯 Expected: {tc['expected']}")
        try:
            ans = run_chatbot_baseline(user_input=tc["input"], interactive=False)
            print(f"\n💬 Response (truncated):\n{ans[:400]}...")
            results.append({"test": tc["name"], "status": "completed", "preview": ans[:200]})
        except Exception as exc:
            print(f"\n❌ Error: {exc}")
            results.append({"test": tc["name"], "status": "error", "error": str(exc)})
        logger.log_event("CHATBOT_TEST", {"name": tc["name"], "result": results[-1]})

    ok = sum(1 for r in results if r["status"] == "completed")
    print(f"\n{'='*70}\n📊 CHATBOT BASELINE: {ok}/{len(_TEST_CASES)} completed\n{'='*70}")
    return results


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_chatbot_tests()
    else:
        run_chatbot_baseline()
