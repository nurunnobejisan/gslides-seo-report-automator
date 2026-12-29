"""Configurable reference-based report blueprint for SEO & AI Visibility decks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class SlideBlueprint:
    slide_id: str
    category: str
    required: bool
    required_metrics: List[str]
    visualization: str


DEFAULT_SEO_BLUEPRINT: List[SlideBlueprint] = [
    SlideBlueprint("p1", "cover", True, [], "title_cover"),
    SlideBlueprint(
        "p2",
        "executive_summary",
        True,
        [
            "organic_revenue",
            "organic_traffic",
            "ranking_keywords",
            "top10_keywords",
            "tracked_top10",
            "referring_domains",
            "ai_visibility",
            "ai_share_of_voice",
        ],
        "kpi_cards",
    ),
    SlideBlueprint("p3", "organic_trend_desktop", True, ["organic_traffic"], "line_chart"),
    SlideBlueprint("p4", "organic_trend_mobile", True, ["organic_traffic"], "line_chart"),
    SlideBlueprint("p5", "keyword_portfolio", True, ["ranking_keywords", "top10_keywords"], "bar_buckets"),
    SlideBlueprint("p6", "tracked_keywords", True, ["tracked_top10"], "ranking_table"),
    SlideBlueprint("p8", "backlinks", True, ["referring_domains", "backlinks"], "kpi_cards"),
    SlideBlueprint("p9", "ai_visibility", True, ["ai_visibility"], "kpi_cards"),
    SlideBlueprint("p10", "ai_by_platform", False, ["ai_visibility"], "comparison_table"),
    SlideBlueprint("p11", "ai_by_topic", False, ["ai_visibility"], "comparison_table"),
    SlideBlueprint("p12", "ai_share_of_voice", True, ["ai_share_of_voice"], "ranking_table"),
    SlideBlueprint("p13", "work_completed", True, ["work_completed_total"], "summary_table"),
    SlideBlueprint("p15", "appendix_definitions", True, [], "text_definitions"),
    SlideBlueprint("p16", "appendix_sources", True, [], "metadata_table"),
]


def export_blueprint() -> List[Dict[str, object]]:
    return [asdict(s) for s in DEFAULT_SEO_BLUEPRINT]
