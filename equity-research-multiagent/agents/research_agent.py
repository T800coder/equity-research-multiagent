"""
agents/research_agent.py
──────────────────────────
Worker Agent #1: gathers company fundamentals and recent qualitative
context (news headlines). This agent does NOT value or judge the
company — its sole job is to collect and hand off clean, structured
information, exactly the kind of narrow, single-responsibility slice
that makes a Supervisor-orchestrated multi-agent system worthwhile
(the Valuation and Risk agents can then run purely on `state["research"]`
without re-fetching anything).
"""
from __future__ import annotations
from state import AgentState, ResearchFindings
from tools.financial_data import load_company
from tools.web_search import search_news


def research_node(state: AgentState) -> dict:
    query = state["company_query"]
    record = load_company(query)

    headlines = search_news(
        record["company_name"],
        fallback_headlines=record.get("recent_headlines", []),
    )

    findings: ResearchFindings = {
        "company_name": record["company_name"],
        "ticker": record["ticker"],
        "sector": record["sector"],
        "business_summary": record["business_summary"],
        "recent_headlines": headlines,
        "key_fundamentals": record["financials"] | {
            "current_price": record["current_price"],
            "shares_outstanding_cr": record["shares_outstanding_cr"],
            "growth_assumptions": record["growth_assumptions"],
        },
    }

    msg = (f"[research] Gathered fundamentals + {len(headlines)} headlines "
           f"for {record['company_name']} ({record['ticker']}).")

    return {
        "research": findings,
        "completed_agents": state.get("completed_agents", []) + ["research"],
        "messages": state.get("messages", []) + [msg],
        "next_agent": "supervisor",
    }
