"""Centralized SEO & AI Visibility metric dictionary derived from inspected references."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class MetricDefinition:
    key: str
    name: str
    data_type: str
    unit: str
    source_requirement: str
    formula: str
    directionality: str  # "higher_better", "lower_better", "neutral"
    display_format: str
    neutral_threshold: float


METRIC_DICTIONARY: Dict[str, MetricDefinition] = {
    "organic_revenue": MetricDefinition(
        key="organic_revenue",
        name="Organic Revenue / Month",
        data_type="float",
        unit="USD",
        source_requirement="Brand reporting or GA4",
        formula="final - baseline; ((final - baseline) / baseline) * 100",
        directionality="higher_better",
        display_format="$X.XK",
        neutral_threshold=5.0,
    ),
    "organic_traffic": MetricDefinition(
        key="organic_traffic",
        name="Est. Organic Traffic",
        data_type="float",
        unit="monthly visits",
        source_requirement="SEMrush Organic Research",
        formula="final - baseline; ((final - baseline) / baseline) * 100",
        directionality="higher_better",
        display_format="X.XK",
        neutral_threshold=5.0,
    ),
    "ranking_keywords": MetricDefinition(
        key="ranking_keywords",
        name="Ranking Keywords (Top 100)",
        data_type="int",
        unit="keywords",
        source_requirement="SEMrush Organic Research",
        formula="sum(Top 3, 4-10, 11-20, 21-100)",
        directionality="higher_better",
        display_format="X,XXX",
        neutral_threshold=5.0,
    ),
    "top10_keywords": MetricDefinition(
        key="top10_keywords",
        name="Keywords in Top 10",
        data_type="int",
        unit="keywords",
        source_requirement="SEMrush Organic Research",
        formula="Top 3 + 4-10",
        directionality="higher_better",
        display_format="X,XXX",
        neutral_threshold=5.0,
    ),
    "tracked_top10": MetricDefinition(
        key="tracked_top10",
        name="Tracked Keywords in Top 10",
        data_type="int",
        unit="keywords",
        source_requirement="SEMrush Position Tracking",
        formula="count(position <= 10)",
        directionality="higher_better",
        display_format="X of Y",
        neutral_threshold=0.0,
    ),
    "referring_domains": MetricDefinition(
        key="referring_domains",
        name="Referring Domains",
        data_type="int",
        unit="domains",
        source_requirement="SEMrush Backlink Analytics",
        formula="final - baseline; ((final - baseline) / baseline) * 100",
        directionality="higher_better",
        display_format="X,XXX",
        neutral_threshold=5.0,
    ),
    "backlinks": MetricDefinition(
        key="backlinks",
        name="Backlinks",
        data_type="int",
        unit="links",
        source_requirement="SEMrush Backlink Analytics",
        formula="final - baseline; ((final - baseline) / baseline) * 100",
        directionality="higher_better",
        display_format="X.XK",
        neutral_threshold=5.0,
    ),
    "ai_visibility": MetricDefinition(
        key="ai_visibility",
        name="AI Visibility Score",
        data_type="float",
        unit="pct",
        source_requirement="Visibility Suite",
        formula="final - baseline (percentage points)",
        directionality="higher_better",
        display_format="XX%",
        neutral_threshold=2.0,
    ),
    "ai_share_of_voice": MetricDefinition(
        key="ai_share_of_voice",
        name="AI Share of Voice",
        data_type="float",
        unit="pct",
        source_requirement="Visibility Suite (comp set)",
        formula="hotel_mentions / sum(comp_set_mentions) * 100",
        directionality="higher_better",
        display_format="XX.X%",
        neutral_threshold=2.0,
    ),
    "work_completed_total": MetricDefinition(
        key="work_completed_total",
        name="Total Optimizations Delivered",
        data_type="int",
        unit="items",
        source_requirement="ClickUp / quarterly deliverables",
        formula="sum(on_page_items + off_page_items)",
        directionality="higher_better",
        display_format="XXX",
        neutral_threshold=0.0,
    ),
}


def get_metric_definition(key: str) -> MetricDefinition:
    return METRIC_DICTIONARY[key]


def export_dictionary() -> List[Dict[str, object]]:
    return [asdict(m) for m in METRIC_DICTIONARY.values()]
