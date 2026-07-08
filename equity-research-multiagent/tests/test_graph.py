"""
tests/test_graph.py
──────────────────────
Tests for the Supervisor routing logic and end-to-end graph execution.
These run fully offline: LLM calls fail over to the deterministic
fallback path (see agents/*.py), so orchestration correctness can be
verified in CI without any API key.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.supervisor import supervisor_route, _decide_recommendation
from graph import run_research


def test_supervisor_routes_research_first():
    state = {"completed_agents": []}
    assert supervisor_route(state) == "research"


def test_supervisor_routes_valuation_after_research():
    state = {"completed_agents": ["research"]}
    assert supervisor_route(state) == "valuation"


def test_supervisor_routes_risk_after_valuation():
    state = {"completed_agents": ["research", "valuation"]}
    assert supervisor_route(state) == "risk"


def test_supervisor_routes_synthesize_when_all_done():
    state = {"completed_agents": ["research", "valuation", "risk"]}
    assert supervisor_route(state) == "synthesize"


def test_decide_recommendation_buy_on_high_upside_low_risk():
    assert _decide_recommendation(20.0, "Low") == "BUY"


def test_decide_recommendation_sell_on_high_downside():
    assert _decide_recommendation(-20.0, "Low") == "SELL"


def test_decide_recommendation_high_risk_caps_buy_to_hold():
    # Even with big upside, High risk should never resolve straight to BUY.
    assert _decide_recommendation(25.0, "High") == "HOLD"


def test_decide_recommendation_high_risk_and_downside_is_sell():
    assert _decide_recommendation(-10.0, "High") == "SELL"


def test_end_to_end_graph_runs_all_agents_infosys():
    result = run_research("Infosys", verbose=False)
    assert set(result["completed_agents"]) == {
        "research", "valuation", "risk", "supervisor"}
    assert result["recommendation"] in {"BUY", "HOLD", "SELL"}
    assert "final_report" in result and len(result["final_report"]) > 100


def test_end_to_end_graph_applies_financial_caveat_for_bank():
    result = run_research("HDFC Bank", verbose=False)
    assert "CAVEAT" in result["valuation"]["valuation_commentary"]


def test_end_to_end_graph_message_trace_has_four_entries():
    result = run_research("TCS", verbose=False)
    # research, valuation, risk, supervisor -> 4 log lines
    assert len(result["messages"]) == 4
