"""
Offline unit tests — no network, no LLM keys required.
Run: pytest tests/test_agent_parsing.py -v
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent.agent import ReActAgent
from src.tools.check_weather import check_weather, _simulated
from src.tools.search_activities import search_activities
from src.tools.search_hotels import search_hotels
from src.tools.tool_registry import get_tools


# ------------- a dummy LLM so we can instantiate ReActAgent without keys
class DummyLLM:
    model_name = "dummy"
    def generate(self, prompt, system_prompt=None):
        return {"content": "", "usage": {}, "latency_ms": 0, "provider": "dummy"}
    def stream(self, prompt, system_prompt=None):
        yield ""


def _agent(version="v1"):
    return ReActAgent(llm=DummyLLM(), tools=get_tools(), max_steps=5, version=version)


# ============================================================ parse_action
def test_parse_action_clean_json():
    out = 'Thought: do it\nAction: {"tool": "check_weather", "args": {"location": "Da Lat", "date": "2026-06-07"}}'
    act = _agent()._parse_action(out)
    assert act and act["tool"] == "check_weather"
    assert act["args"]["location"] == "Da Lat"


def test_parse_action_markdown_fences():
    out = 'Thought: x\nAction: ```json\n{"tool": "search_hotels", "args": {"location": "Hanoi", "max_price": 500000}}\n```'
    act = _agent()._parse_action(out)
    assert act and act["tool"] == "search_hotels"
    assert act["args"]["max_price"] == 500000


def test_parse_action_multiline():
    out = (
        'Thought: y\n'
        'Action: {\n  "tool": "search_activities",\n  "args": {"location": "Hue", "weather_condition": "Rain"}\n}\n'
        'Observation: pending'
    )
    act = _agent()._parse_action(out)
    assert act and act["tool"] == "search_activities"
    assert act["args"]["weather_condition"] == "Rain"


def test_parse_action_legacy_kv():
    out = 'Action: check_weather(location="Sapa", date="2026-06-07")'
    act = _agent()._parse_action(out)
    assert act and act["tool"] == "check_weather"
    assert act["args"]["location"] == "Sapa"


def test_parse_action_returns_none_when_missing():
    out = "Thought: I will just talk.\nFinal Answer: hi"
    assert _agent()._parse_action(out) is None


# ============================================================ final_answer
def test_extract_final_answer_simple():
    out = "Thought: done.\nFinal Answer: It's sunny in Da Lat."
    ans = _agent()._extract_final_answer(out)
    assert ans == "It's sunny in Da Lat."


def test_extract_final_answer_trims_trailing_thought():
    out = "Final Answer: Booked.\n\nThought: should I add more?\nAction: ..."
    assert _agent()._extract_final_answer(out) == "Booked."


def test_extract_final_answer_missing():
    assert _agent()._extract_final_answer("Thought: nope") is None


# ============================================================ execute_tool
def test_execute_unknown_tool_returns_hallucination_message():
    msg = _agent()._execute_tool("not_a_tool", {})
    assert "does not exist" in msg
    assert "check_weather" in msg


def test_execute_tool_bad_args_returns_error():
    msg = _agent()._execute_tool("check_weather", {"wrong": "arg"})
    assert "Error calling check_weather" in msg


def test_execute_tool_happy_path_fallback():
    msg = _agent()._execute_tool("check_weather", {"location": "Da Lat", "date": "2026-06-07"})
    assert "Da Lat" in msg
    assert "Temperature" in msg


# ============================================================ tool fallbacks
def test_weather_fallback_known_city():
    out = _simulated("Da Lat", "2026-06-07")
    assert "Clear" in out and "Da Lat" in out


def test_weather_fallback_unknown_city_defaults():
    out = _simulated("Atlantis", "2026-06-07")
    assert "Atlantis" in out


def test_hotels_fallback_within_budget():
    # No SerpAPI key in CI — guaranteed fallback path
    out = search_hotels("Da Lat", 500000)
    assert "Da Lat" in out


def test_hotels_fallback_rejects_bad_price():
    out = search_hotels("Da Lat", "not-a-number")
    assert "Error" in out


def test_activities_fallback_branches_on_weather():
    rainy = search_activities("Da Lat", "Rain")
    sunny = search_activities("Da Lat", "Clear")
    assert "indoor" in rainy.lower()
    assert "outdoor" in sunny.lower()


# ============================================================ system prompt
def test_system_prompt_lists_tools_and_format():
    p = _agent("v1").get_system_prompt()
    assert "check_weather" in p and "search_hotels" in p and "search_activities" in p
    assert "Thought:" in p and "Action:" in p and "Final Answer" in p


def test_v2_prompt_has_fewshot_and_guardrails():
    p = _agent("v2").get_system_prompt()
    assert "FEW-SHOT EXAMPLE" in p
    assert "GUARDRAILS" in p
