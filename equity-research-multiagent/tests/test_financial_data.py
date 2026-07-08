"""
tests/test_financial_data.py
───────────────────────────────
Tests for ticker resolution and data loading.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from tools.financial_data import resolve_ticker, load_company, list_available_companies


def test_resolve_ticker_exact_alias():
    assert resolve_ticker("infosys") == "INFY"
    assert resolve_ticker("TCS") == "TCS"


def test_resolve_ticker_case_insensitive():
    assert resolve_ticker("Infosys") == "INFY"
    assert resolve_ticker("HDFC Bank") == "HDFCBANK"


def test_resolve_ticker_unknown_raises():
    with pytest.raises(ValueError):
        resolve_ticker("some totally unknown company xyz")


def test_load_company_returns_expected_fields():
    record = load_company("Infosys")
    assert record["ticker"] == "INFY"
    assert "financials" in record
    assert "growth_assumptions" in record
    assert record["financials"]["revenue_cr"] > 0


def test_list_available_companies():
    companies = list_available_companies()
    assert "INFY" in companies
    assert "TCS" in companies
    assert "HDFCBANK" in companies
