"""
state.py
─────────
Shared graph state passed between every agent node. Using a single
TypedDict keeps the Supervisor pattern simple: each worker agent reads
what it needs and writes back only its own fields, and the Supervisor
node decides routing by inspecting `next_agent`.
"""
from __future__ import annotations
from typing import TypedDict, List, Optional, Literal

AgentName = Literal["research", "valuation", "risk", "supervisor", "END"]


class ResearchFindings(TypedDict, total=False):
    company_name: str
    ticker: str
    sector: str
    business_summary: str
    recent_headlines: List[str]
    key_fundamentals: dict  # revenue, net_income, fcf, debt, equity, etc.


class ValuationOutput(TypedDict, total=False):
    dcf_fair_value_per_share: float
    current_price: float
    upside_pct: float
    pe_ratio: float
    roe_pct: float
    ev_ebitda: float
    valuation_commentary: str


class RiskOutput(TypedDict, total=False):
    risk_flags: List[str]
    debt_to_equity: float
    interest_coverage: float
    risk_rating: str  # Low / Medium / High
    risk_commentary: str


class AgentState(TypedDict, total=False):
    # ── input ──────────────────────────────────────────────
    company_query: str          # e.g. "Infosys" or ticker "INFY"

    # ── worker outputs ─────────────────────────────────────
    research: ResearchFindings
    valuation: ValuationOutput
    risk: RiskOutput

    # ── orchestration bookkeeping ───────────────────────────
    next_agent: AgentName
    completed_agents: List[str]
    messages: List[str]         # human-readable trace log

    # ── final synthesis ─────────────────────────────────────
    recommendation: str         # BUY / HOLD / SELL
    final_report: str
