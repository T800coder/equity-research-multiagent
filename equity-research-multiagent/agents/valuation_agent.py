"""
agents/valuation_agent.py
───────────────────────────
Worker Agent #2: turns the Research Agent's fundamentals into a
valuation view — DCF fair value, standard ratios, and an LLM-written
commentary paragraph. The valuation MATH is deliberately deterministic
(tools/dcf.py) so numbers are auditable; only the *commentary* is
delegated to the LLM.

Domain nuance handled explicitly: the standard Enterprise-Value DCF
bridge breaks down for banks/NBFCs, where debt is an operating input,
not a financing choice. Rather than silently emitting a nonsensical
fair value, this agent flags the sector and downgrades the DCF to an
illustrative-only figure with an explicit caveat.
"""
from __future__ import annotations
from state import AgentState, ValuationOutput
from tools.dcf import run_dcf, compute_ratios

FINANCIAL_SECTORS = {"Banking & Financial Services", "NBFC", "Insurance"}


def _get_llm():
    """Lazily create an LLM client. Supports Groq (default) or Ollama."""
    import os
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1"), temperature=0.2)
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
                     temperature=0.2)


def valuation_node(state: AgentState) -> dict:
    research = state["research"]
    fin = research["key_fundamentals"]
    g = fin["growth_assumptions"]
    sector = research["sector"]
    is_financial = sector in FINANCIAL_SECTORS

    dcf = run_dcf(
        free_cash_flow=fin["free_cash_flow_cr"],
        growth_rate=g["revenue_growth_next_5y"],
        terminal_growth=g["terminal_growth"],
        wacc=g["wacc"],
        total_debt=fin["total_debt_cr"],
        cash=fin["cash_and_equivalents_cr"],
        shares_outstanding=fin["shares_outstanding_cr"],
    )
    ratios = compute_ratios(fin, fin["current_price"], fin["shares_outstanding_cr"])

    upside_pct = round(
        (dcf.fair_value_per_share - fin["current_price"]) / fin["current_price"] * 100, 1
    )

    caveat = ""
    if is_financial:
        caveat = (
            " CAVEAT: this is a Banking & Financial Services company — debt and "
            "cash are core operating inputs, not discretionary financing, so a "
            "standard Enterprise-Value DCF bridge is not meaningful here. Treat "
            "the DCF fair value as illustrative only; a bank should instead be "
            "valued on an FCFE / excess-return-to-equity or P/B-ROE framework."
        )

    prompt = (
        f"You are an equity research analyst. Write a 3-4 sentence valuation "
        f"commentary for {research['company_name']} ({research['ticker']}).\n"
        f"DCF fair value/share: {dcf.fair_value_per_share} vs current price "
        f"{fin['current_price']} ({upside_pct}% implied upside).\n"
        f"P/E: {ratios['pe_ratio']}, ROE: {ratios['roe_pct']}%, "
        f"EV/EBITDA: {ratios['ev_ebitda']}.\n"
        f"Be specific about what is driving the valuation gap.{caveat}"
    )

    try:
        llm = _get_llm()
        commentary = llm.invoke(prompt).content.strip()
    except Exception as e:
        commentary = (
            f"[LLM unavailable locally: {e}] DCF implies {upside_pct}% "
            f"{'upside' if upside_pct >= 0 else 'downside'} vs the current price "
            f"of {fin['current_price']}, at a trading multiple of "
            f"{ratios['pe_ratio']}x P/E and {ratios['roe_pct']}% ROE."
            + caveat
        )

    output: ValuationOutput = {
        "dcf_fair_value_per_share": dcf.fair_value_per_share,
        "current_price": fin["current_price"],
        "upside_pct": upside_pct,
        "pe_ratio": ratios["pe_ratio"],
        "roe_pct": ratios["roe_pct"],
        "ev_ebitda": ratios["ev_ebitda"],
        "valuation_commentary": commentary,
    }

    msg = (f"[valuation] DCF fair value {dcf.fair_value_per_share} "
           f"({upside_pct:+.1f}% vs market) | P/E {ratios['pe_ratio']} | "
           f"ROE {ratios['roe_pct']}%"
           + (" | FINANCIAL-SECTOR CAVEAT APPLIED" if is_financial else ""))

    return {
        "valuation": output,
        "completed_agents": state.get("completed_agents", []) + ["valuation"],
        "messages": state.get("messages", []) + [msg],
        "next_agent": "supervisor",
    }
