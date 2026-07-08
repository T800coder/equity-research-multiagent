"""
agents/risk_agent.py
──────────────────────
Worker Agent #3: a credit-risk-style screen — leverage, coverage, and
qualitative red flags from recent news. This mirrors the kind of
checklist a credit risk analyst (e.g. at a firm like Apollo) runs
before an equity or credit view is finalised: it doesn't ask "is this
cheap?" (that's the Valuation Agent's job) but "what could go wrong,
and can the company absorb it?"
"""
from __future__ import annotations
from state import AgentState, RiskOutput
from tools.dcf import compute_ratios

_NEGATIVE_KEYWORDS = [
    "scrutiny", "probe", "investigation", "downgrade", "default",
    "lawsuit", "fraud", "resign", "attrition", "layoff", "delay",
    "miss", "weak", "decline", "concern",
]


def _rate_risk(debt_to_equity: float, interest_coverage: float,
                num_flags: int) -> str:
    score = 0
    if debt_to_equity > 1.5:
        score += 2
    elif debt_to_equity > 0.6:
        score += 1
    if interest_coverage < 3:
        score += 2
    elif interest_coverage < 6:
        score += 1
    score += min(num_flags, 2)

    if score >= 4:
        return "High"
    if score >= 2:
        return "Medium"
    return "Low"


def _get_llm():
    import os
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1"), temperature=0.2)
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
                     temperature=0.2)


def risk_node(state: AgentState) -> dict:
    research = state["research"]
    fin = research["key_fundamentals"]
    ratios = compute_ratios(fin, fin["current_price"], fin["shares_outstanding_cr"])

    headline_flags = [
        h for h in research.get("recent_headlines", [])
        if any(kw in h.lower() for kw in _NEGATIVE_KEYWORDS)
    ]

    structural_flags = []
    if ratios["debt_to_equity"] > 1.5:
        structural_flags.append(
            f"Elevated leverage: Debt/Equity = {ratios['debt_to_equity']}")
    if ratios["interest_coverage"] < 3:
        structural_flags.append(
            f"Thin interest coverage: EBIT/Interest = {ratios['interest_coverage']}x")

    all_flags = structural_flags + [f"News flag: {h}" for h in headline_flags]
    rating = _rate_risk(ratios["debt_to_equity"], ratios["interest_coverage"],
                        len(all_flags))

    prompt = (
        f"You are a credit-risk analyst. In 2-3 sentences, summarise the risk "
        f"profile of {research['company_name']}. Debt/Equity: "
        f"{ratios['debt_to_equity']}, Interest Coverage: "
        f"{ratios['interest_coverage']}x, Risk Rating: {rating}. "
        f"Flags identified: {all_flags if all_flags else 'none'}."
    )
    try:
        llm = _get_llm()
        commentary = llm.invoke(prompt).content.strip()
    except Exception as e:
        commentary = (
            f"[LLM unavailable locally: {e}] Risk rating: {rating}. "
            f"Debt/Equity of {ratios['debt_to_equity']} and interest coverage "
            f"of {ratios['interest_coverage']}x "
            + (f"with {len(all_flags)} flag(s) identified: {'; '.join(all_flags)}."
               if all_flags else "with no material structural or news flags.")
        )

    output: RiskOutput = {
        "risk_flags": all_flags,
        "debt_to_equity": ratios["debt_to_equity"],
        "interest_coverage": ratios["interest_coverage"],
        "risk_rating": rating,
        "risk_commentary": commentary,
    }

    msg = (f"[risk] Rating={rating} | D/E={ratios['debt_to_equity']} | "
           f"IntCov={ratios['interest_coverage']}x | {len(all_flags)} flag(s)")

    return {
        "risk": output,
        "completed_agents": state.get("completed_agents", []) + ["risk"],
        "messages": state.get("messages", []) + [msg],
        "next_agent": "supervisor",
    }
