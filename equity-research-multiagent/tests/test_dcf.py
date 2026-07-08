"""
tests/test_dcf.py
────────────────────
Unit tests for the deterministic valuation math. Run with:
    pytest tests/ -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from tools.dcf import run_dcf, compute_ratios


def test_dcf_basic_sanity():
    result = run_dcf(
        free_cash_flow=1000, growth_rate=0.10, terminal_growth=0.04,
        wacc=0.12, total_debt=500, cash=200, shares_outstanding=100,
    )
    assert result.fair_value_per_share > 0
    assert result.enterprise_value == pytest.approx(
        result.pv_explicit_fcf + result.pv_terminal_value, rel=1e-6)
    assert result.equity_value == pytest.approx(
        result.enterprise_value - 500 + 200, rel=1e-6)


def test_dcf_raises_when_wacc_below_terminal_growth():
    with pytest.raises(ValueError):
        run_dcf(free_cash_flow=1000, growth_rate=0.10, terminal_growth=0.12,
                wacc=0.10, total_debt=0, cash=0, shares_outstanding=100)


def test_dcf_higher_growth_increases_fair_value():
    low = run_dcf(free_cash_flow=1000, growth_rate=0.05, terminal_growth=0.03,
                  wacc=0.12, total_debt=0, cash=0, shares_outstanding=100)
    high = run_dcf(free_cash_flow=1000, growth_rate=0.15, terminal_growth=0.03,
                   wacc=0.12, total_debt=0, cash=0, shares_outstanding=100)
    assert high.fair_value_per_share > low.fair_value_per_share


def test_compute_ratios_basic():
    financials = {
        "net_income_cr": 1000, "total_equity_cr": 5000, "ebitda_cr": 2000,
        "ebit_cr": 1800, "total_debt_cr": 1000,
        "cash_and_equivalents_cr": 300, "interest_expense_cr": 100,
    }
    ratios = compute_ratios(financials, current_price=50, shares_outstanding=200)
    assert ratios["eps"] == pytest.approx(5.0)
    assert ratios["pe_ratio"] == pytest.approx(10.0)
    assert ratios["roe_pct"] == pytest.approx(20.0)
    assert ratios["debt_to_equity"] == pytest.approx(0.2)
    assert ratios["interest_coverage"] == pytest.approx(18.0)


def test_compute_ratios_handles_zero_interest_gracefully():
    financials = {
        "net_income_cr": 100, "total_equity_cr": 500, "ebitda_cr": 200,
        "ebit_cr": 150, "total_debt_cr": 0,
        "cash_and_equivalents_cr": 50, "interest_expense_cr": 0,
    }
    ratios = compute_ratios(financials, current_price=10, shares_outstanding=100)
    assert ratios["interest_coverage"] > 0  # should not raise ZeroDivisionError
