"""
agents/supervisor.py
──────────────────────
The Supervisor node. This is the orchestration brain of the Supervisor
pattern: on each visit it looks at `completed_agents` and decides which
worker to route to next. Once all three workers (research, valuation,
risk) have reported in, the supervisor synthesises their outputs into a
single BUY / HOLD / SELL recommendation and a final written report —
resolving any tension between the Valuation Agent's number and the Risk
Agent's rating itself, the way a senior analyst reconciles junior
analysts' work.

Routing table:
    no research yet        -> research
    research, no valuation -> valuation
    valuation, no risk     -> risk
    all three done         -> synthesize -> END
"""
from __future__ import annotations
from state import AgentState


def _get_llm():
    import os
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1"), temperature=0.3)
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
                     temperature=0.3)


def supervisor_route(state: AgentState) -> str:
    """Conditional-edge function: pure routing decision, no side effects."""
    done = set(state.get("completed_agents", []))
    if "research" not in done:
        return "research"
    if "valuation" not in done:
        return "valuation"
    if "risk" not in done:
        return "risk"
    return "synthesize"


def _decide_recommendation(upside_pct: float, risk_rating: str) -> str:
    """Reconcile the Valuation Agent's number with the Risk Agent's rating."""
    if risk_rating == "High":
        # High risk caps the call even if valuation looks cheap.
        return "SELL" if upside_pct < 0 else "HOLD"
    if upside_pct >= 15:
        return "BUY"
    if upside_pct <= -15:
        return "SELL"
    return "HOLD"


def synthesize_node(state: AgentState) -> dict:
    research = state["research"]
    valuation = state["valuation"]
    risk = state["risk"]

    recommendation = _decide_recommendation(valuation["upside_pct"],
                                            risk["risk_rating"])

    prompt = (
        f"You are the lead analyst finalising a research note on "
        f"{research['company_name']} ({research['ticker']}).\n\n"
        f"Business: {research['business_summary']}\n\n"
        f"Valuation: DCF fair value {valuation['dcf_fair_value_per_share']} vs "
        f"price {valuation['current_price']} ({valuation['upside_pct']:+.1f}%). "
        f"{valuation['valuation_commentary']}\n\n"
        f"Risk: rating {risk['risk_rating']}. {risk['risk_commentary']}\n\n"
        f"Final call: {recommendation}.\n\n"
        f"Write a concise 4-6 sentence equity research note synthesising all "
        f"three inputs into a coherent thesis, explicitly justifying the "
        f"{recommendation} call and noting the single biggest risk to the thesis."
    )

    try:
        llm = _get_llm()
        synthesis = llm.invoke(prompt).content.strip()
    except Exception as e:
        synthesis = (
            f"[LLM unavailable locally: {e}] {research['company_name']} trades at "
            f"{valuation['current_price']} against a DCF fair value of "
            f"{valuation['dcf_fair_value_per_share']} "
            f"({valuation['upside_pct']:+.1f}%), with a {risk['risk_rating']}-risk "
            f"profile (D/E {risk['debt_to_equity']}, interest coverage "
            f"{risk['interest_coverage']}x). Recommendation: {recommendation}."
        )

    report = _format_report(research, valuation, risk, recommendation, synthesis)

    msg = f"[supervisor] Synthesis complete -> {recommendation}"

    return {
        "recommendation": recommendation,
        "final_report": report,
        "completed_agents": state.get("completed_agents", []) + ["supervisor"],
        "messages": state.get("messages", []) + [msg],
        "next_agent": "END",
    }


def _format_report(research, valuation, risk, recommendation, synthesis) -> str:
    flags = "\n".join(f"  - {f}" for f in risk["risk_flags"]) or "  - None identified"
    headlines = "\n".join(f"  - {h}" for h in research["recent_headlines"])
    return f"""# Equity Research Note: {research['company_name']} ({research['ticker']})

**Recommendation: {recommendation}**

## Business Overview
Sector: {research['sector']}
{research['business_summary']}

## Recent Headlines
{headlines}

## Valuation
| Metric | Value |
|---|---|
| DCF Fair Value / Share | {valuation['dcf_fair_value_per_share']} |
| Current Price | {valuation['current_price']} |
| Implied Upside/Downside | {valuation['upside_pct']:+.1f}% |
| P/E Ratio | {valuation['pe_ratio']}x |
| ROE | {valuation['roe_pct']}% |
| EV/EBITDA | {valuation['ev_ebitda']}x |

{valuation['valuation_commentary']}

## Risk Assessment
**Risk Rating: {risk['risk_rating']}**
| Metric | Value |
|---|---|
| Debt/Equity | {risk['debt_to_equity']} |
| Interest Coverage | {risk['interest_coverage']}x |

Flags:
{flags}

{risk['risk_commentary']}

## Analyst Synthesis
{synthesis}

---
*Generated by ResearchDesk AI — a multi-agent equity research system.*
*Research → Valuation → Risk → Supervisor synthesis (LangGraph Supervisor pattern).*
"""
