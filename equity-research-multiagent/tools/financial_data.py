"""
tools/financial_data.py
─────────────────────────
Loads company fundamentals. Ships with a bundled sample dataset
(`data/sample_companies.json`) covering INFY, TCS, and HDFCBANK so the
system runs fully offline out of the box. Swap `load_company()` for a
real data-vendor call (e.g. yfinance, Screener.in API, Alpha Vantage)
without touching any agent code — that's the point of keeping I/O in a
tool layer separate from agent logic.
"""
from __future__ import annotations
import json
import os
from difflib import get_close_matches

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data",
                           "sample_companies.json")

_ALIASES = {
    "infosys": "INFY", "infy": "INFY",
    "tcs": "TCS", "tata consultancy": "TCS", "tata consultancy services": "TCS",
    "hdfc": "HDFCBANK", "hdfc bank": "HDFCBANK", "hdfcbank": "HDFCBANK",
}


def _load_all() -> dict:
    with open(_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_ticker(query: str) -> str:
    """Fuzzy-match a free-text company query to a ticker in the dataset."""
    q = query.strip().lower()
    if q in _ALIASES:
        return _ALIASES[q]
    all_data = _load_all()
    if query.upper() in all_data:
        return query.upper()
    match = get_close_matches(q, list(_ALIASES.keys()), n=1, cutoff=0.5)
    if match:
        return _ALIASES[match[0]]
    raise ValueError(
        f"Could not resolve '{query}' to a known company. "
        f"Available: {sorted(set(_ALIASES.values()))}")


def load_company(query: str) -> dict:
    """Return the full fundamentals record for a resolved ticker."""
    ticker = resolve_ticker(query)
    all_data = _load_all()
    record = dict(all_data[ticker])
    record["ticker"] = ticker
    return record


def list_available_companies() -> list:
    return sorted(set(_ALIASES.values()))
