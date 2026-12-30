"""Tests for v5.15.0 canonical Google Slides deck naming standard."""

from backend.analytics.reporting_rules import format_deck_title


def test_format_deck_title_matches_cogwheel_standard():
    assert (
        format_deck_title("Renaissance Birmingham Ross Bridge Golf Resort & Spa")
        == "Final SEO & AI Visibility Analysis - Renaissance Birmingham Ross Bridge Golf Resort & Spa"
    )
    assert (
        format_deck_title("Hotel La Jolla")
        == "Final SEO & AI Visibility Analysis - Hotel La Jolla"
    )
    assert (
        format_deck_title("  Hotel   Vanity  ")
        == "Final SEO & AI Visibility Analysis - Hotel Vanity"
    )
    assert format_deck_title("") == "Final SEO & AI Visibility Analysis"
