"""
tools/web_search.py
─────────────────────
Thin wrapper around the `ddgs` (DuckDuckGo Search) library, used by the
Research Agent to pull recent news/qualitative context. Falls back to the
bundled `recent_headlines` in the sample dataset when there is no network
access (e.g. offline grading environments, CI, or this repo's own test
suite), so the system degrades gracefully instead of crashing.
"""
from __future__ import annotations
from typing import List


def search_news(query: str, fallback_headlines: List[str] | None = None) -> List[str]:
    """
    Attempt a real DuckDuckGo search; fall back to bundled headlines if the
    network call fails (no internet, rate-limited, sandboxed CI, etc.).
    """
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(f"{query} stock news", max_results=5))
        lines = [r.get("title", "") + " — " + r.get("body", "")[:120]
                 for r in results if r.get("title")]
        return lines[:5] if lines else (fallback_headlines or [])
    except Exception:
        return fallback_headlines or ["No live news available (offline mode)."]
