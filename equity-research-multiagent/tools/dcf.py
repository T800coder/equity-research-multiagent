"""
tools/dcf.py
─────────────
A deterministic, from-scratch Discounted Cash Flow (DCF) calculator and
ratio-analysis helper. This is the same FCFE-style approach used in the
Infosys DCF model referenced in the README — a 5-year explicit forecast
plus a Gordon-growth terminal value, discounted at WACC.

No LLM is involved here: valuation math must be deterministic and
auditable, so it lives in a plain tool function the Valuation Agent calls.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class DCFResult:
    fair_value_per_share: float
    pv_explicit_fcf: float
    pv_terminal_value: float
    enterprise_value: float
    equity_value: float
    terminal_value: float


def run_dcf(
    free_cash_flow: float,
    growth_rate: float,
    terminal_growth: float,
    wacc: float,
    total_debt: float,
    cash: float,
    shares_outstanding: float,
    forecast_years: int = 5,
) -> DCFResult:
    """
    Project `forecast_years` of FCF growing at `growth_rate`, discount each
    year at `wacc`, add a Gordon-growth terminal value, then bridge from
    Enterprise Value to per-share equity value.
    """
    if wacc <= terminal_growth:
        raise ValueError("WACC must exceed terminal growth rate for a stable DCF.")

    pv_explicit = 0.0
    fcf = free_cash_flow
    for year in range(1, forecast_years + 1):
        fcf = fcf * (1 + growth_rate)
        discount_factor = (1 + wacc) ** year
        pv_explicit += fcf / discount_factor

    terminal_value = (fcf * (1 + terminal_growth)) / (wacc - terminal_growth)
    pv_terminal = terminal_value / ((1 + wacc) ** forecast_years)

    enterprise_value = pv_explicit + pv_terminal
    equity_value = enterprise_value - total_debt + cash
    fair_value_per_share = equity_value / shares_outstanding

    return DCFResult(
        fair_value_per_share=round(fair_value_per_share, 2),
        pv_explicit_fcf=round(pv_explicit, 2),
        pv_terminal_value=round(pv_terminal, 2),
        enterprise_value=round(enterprise_value, 2),
        equity_value=round(equity_value, 2),
        terminal_value=round(terminal_value, 2),
    )


def compute_ratios(financials: dict, current_price: float,
                    shares_outstanding: float) -> dict:
    """Standard equity-research ratio set computed from raw financials."""
    net_income = financials["net_income_cr"]
    equity = financials["total_equity_cr"]
    ebitda = financials["ebitda_cr"]
    ebit = financials["ebit_cr"]
    debt = financials["total_debt_cr"]
    interest = financials.get("interest_expense_cr", 0) or 1e-6

    eps = net_income / shares_outstanding
    pe_ratio = current_price / eps if eps else float("nan")
    roe_pct = (net_income / equity) * 100 if equity else float("nan")
    market_cap = current_price * shares_outstanding
    ev = market_cap + debt - financials.get("cash_and_equivalents_cr", 0)
    ev_ebitda = ev / ebitda if ebitda else float("nan")
    debt_to_equity = debt / equity if equity else float("nan")
    interest_coverage = ebit / interest if interest else float("nan")

    return {
        "eps": round(eps, 2),
        "pe_ratio": round(pe_ratio, 2),
        "roe_pct": round(roe_pct, 2),
        "ev_ebitda": round(ev_ebitda, 2),
        "debt_to_equity": round(debt_to_equity, 2),
        "interest_coverage": round(interest_coverage, 2),
    }
