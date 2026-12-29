"""Automatic file classification for uploaded SEO data sources."""

from __future__ import annotations

from pathlib import Path

CATEGORY_KEYWORDS = {
    "Organic Traffic": ("traffic", "session", "organic"),
    "Organic Revenue": ("revenue", "booking", "sales"),
    "Google Search Console": ("gsc", "search_console", "clicks", "impressions"),
    "Keyword Rankings": ("keyword", "ranking", "position", "serp"),
    "Backlink Analysis": ("backlink", "referring", "domain", "link"),
    "AI Visibility": ("ai", "visibility", "chatgpt", "gemini", "sov"),
    "Competitor Analysis": ("competitor", "comp_set", "benchmark"),
    "Technical SEO": ("technical", "crawl", "sitemap", "cwv"),
}


def classify_file(filename: str) -> str:
    """Guess a human-readable SEO category from filename keywords."""
    stem = Path(filename or "").stem.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(k in stem for k in keywords):
            return category
    return "Other"
