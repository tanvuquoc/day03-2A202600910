"""
CLI runner for the ReAct agent. Supports interactive REPL and batch test mode.

Usage:
  python -m src.run_agent --v1 --test
  python -m src.run_agent --v2 --test
  python -m src.run_agent --v2 -i     # interactive
"""

import argparse
import os

from dotenv import load_dotenv

from src.agent.agent import ReActAgent
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger
from src.tools.tool_registry import get_tools


def _make_provider() -> LLMProvider:
    """Lazy-import heavy providers so users without llama-cpp/google-generativeai
    can still run the OpenAI path."""
    load_dotenv()
    provider = os.getenv("DEFAULT_PROVIDER", "openai").lower()
    model = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
    if provider == "openai":
        from src.core.openai_provider import OpenAIProvider
        return OpenAIProvider(model_name=model)
    if provider in ("gemini", "google"):
        from src.core.gemini_provider import GeminiProvider
        return GeminiProvider(model_name=model, api_key=os.getenv("GEMINI_API_KEY"))
    if provider == "local":
        from src.core.local_provider import LocalProvider
        return LocalProvider(model_path=os.getenv("LOCAL_MODEL_PATH"))
    raise ValueError(f"Unknown DEFAULT_PROVIDER={provider!r}")


def build_agent(version: str = "v1", max_steps: int = 10) -> ReActAgent:
    return ReActAgent(llm=_make_provider(), tools=get_tools(),
                      max_steps=max_steps, version=version)


_TEST_CASES = [
    {
        "name": "Simple Weather Check",
        "input": "Thời tiết ở Đà Lạt cuối tuần này thế nào?",
        "expected": "Calls check_weather once → returns forecast.",
    },
    {
        "name": "Hotel Search",
        "input": "Tìm khách sạn ở Đà Lạt dưới 500k một đêm",
        "expected": "Calls search_hotels(location='Da Lat', max_price=500000).",
    },
    {
        "name": "Multi-step Branching (KEY TEST)",
        "input": (
            "Tôi định đi Đà Lạt vào cuối tuần này. Kiểm tra xem thời tiết thế nào nhé. "
            "Nếu trời không mưa, hãy tìm cho tôi một khách sạn dưới 500k và 2 địa điểm "
            "đi dạo ngoài trời. Nếu trời mưa, hãy gợi ý quán cafe đẹp."
        ),
        "expected": "check_weather → branch → search_hotels + search_activities.",
    },
    {
        "name": "Rainy-day activities",
        "input": "Trời đang mưa ở Hà Nội, gợi ý quán cafe đẹp cho tôi",
        "expected": "Calls search_activities(location='Hanoi', weather_condition='Rain').",
    },
]


def run_interactive(version: str):
    agent = build_agent(version)
    print(f"\n{'='*60}\n🤖 ReAct Agent ({version.upper()}) — Interactive")
    print(f"Model: {agent.llm.model_name} | Tools: "
          f"{', '.join(t['name'] for t in agent.tools)} | Max steps: {agent.max_steps}")
    print(f"{'='*60}\nType 'quit' to exit.\n")
    while True:
        try:
            q = input("\n🧑 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Bye.")
            break
        if q.lower() in {"quit", "exit", "q"}:
            print("👋 Bye.")
            break
        if not q:
            continue
        ans = agent.run(q)
        print(f"\n{'='*60}\n🎯 FINAL ANSWER:\n{'='*60}\n{ans}\n{'='*60}")


def run_batch_tests(version: str):
    agent = build_agent(version)
    print(f"\n{'='*70}\n🧪 ReAct Agent ({version.upper()}) — Test Suite\n{'='*70}")
    results = []
    for i, tc in enumerate(_TEST_CASES, 1):
        print(f"\n{'━'*70}\n📋 Test {i}/{len(_TEST_CASES)}: {tc['name']}")
        print(f"📝 Input: {tc['input'][:80]}...")
        print(f"🎯 Expected: {tc['expected']}\n{'━'*70}")
        try:
            ans = agent.run(tc["input"])
            print(f"\n🎯 Answer (truncated):\n{ans[:800]}")
            results.append({"test": tc["name"], "status": "success", "preview": ans[:300]})
        except Exception as exc:
            print(f"\n❌ Error: {exc}")
            results.append({"test": tc["name"], "status": "error", "error": str(exc)})
        logger.log_event("AGENT_TEST", {
            "version": version, "name": tc["name"], "result": results[-1],
        })

    ok = sum(1 for r in results if r["status"] == "success")
    print(f"\n{'='*70}\n📊 AGENT ({version.upper()}): {ok}/{len(_TEST_CASES)} passed\n{'='*70}")
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--v1", action="store_true")
    parser.add_argument("--v2", action="store_true")
    parser.add_argument("--test", "-t", action="store_true")
    parser.add_argument("--interactive", "-i", action="store_true")
    args = parser.parse_args()

    version = "v2" if args.v2 else "v1"
    if args.test:
        run_batch_tests(version)
    else:
        run_interactive(version)


if __name__ == "__main__":
    main()
