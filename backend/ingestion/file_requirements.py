"""Central SEO Report Data Requirements & Smart File Checklist registry."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class FileRequirement:
    requirement_id: str
    category: str
    display_name: str
    suggested_filename: str
    description: str
    purpose: str
    required: bool
    source_platform: str
    supported_formats: List[str]
    expected_columns: List[str]
    related_metrics: List[str]


FILE_REQUIREMENTS: List[FileRequirement] = [
    FileRequirement(
        requirement_id="ga4_organic_traffic",
        category="Website Traffic & Performance",
        display_name="Organic Traffic",
        suggested_filename="organic_traffic.xlsx",
        description="Monthly organic sessions and users.",
        purpose="Drives Slide 2 KPI card and Slides 3–4 organic trend.",
        required=True,
        source_platform="Google Analytics 4 / SEMrush",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["date", "organic sessions", "organic users"],
        related_metrics=["organic_traffic"],
    ),
    FileRequirement(
        requirement_id="ga4_organic_revenue",
        category="Website Traffic & Performance",
        display_name="Organic Revenue",
        suggested_filename="organic_revenue.xlsx",
        description="Monthly revenue from unpaid organic search.",
        purpose="Drives Slide 2 organic revenue tile (conditional).",
        required=False,
        source_platform="Google Analytics 4 / Brand Reporting",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["date", "organic revenue", "transactions"],
        related_metrics=["organic_revenue"],
    ),
    FileRequirement(
        requirement_id="gsc_performance",
        category="Google Search Console",
        display_name="Search Performance",
        suggested_filename="gsc_performance.xlsx",
        description="Clicks, impressions, CTR, and average position by date.",
        purpose="Supports search visibility and trend validation.",
        required=True,
        source_platform="Google Search Console",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["date", "clicks", "impressions", "ctr", "average position"],
        related_metrics=["gsc_clicks", "gsc_impressions", "click_through_rate", "average_position"],
    ),
    FileRequirement(
        requirement_id="keyword_rankings",
        category="Keyword Rankings",
        display_name="Keyword Rankings",
        suggested_filename="keyword_rankings.xlsx",
        description="Current vs previous keyword positions and volume.",
        purpose="Drives Slides 5–6 keyword portfolio and tracked keywords.",
        required=True,
        source_platform="SEMrush / Ahrefs / SE Ranking",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["keyword", "current position", "previous position", "search volume"],
        related_metrics=["ranking_keywords", "top10_keywords", "tracked_top10"],
    ),
    FileRequirement(
        requirement_id="backlink_overview",
        category="Backlink Analysis",
        display_name="Backlink Overview",
        suggested_filename="backlink_overview.xlsx",
        description="Total backlinks, referring domains, and authority score.",
        purpose="Drives Slide 2 & Slide 8 backlink performance.",
        required=True,
        source_platform="Ahrefs / SEMrush / Moz",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["total backlinks", "referring domains"],
        related_metrics=["backlinks", "referring_domains"],
    ),
    FileRequirement(
        requirement_id="technical_audit",
        category="Technical SEO",
        display_name="Technical Site Audit",
        suggested_filename="technical_audit.xlsx",
        description="Crawl errors, warnings, notices, and affected URLs.",
        purpose="Supports technical health & Appendix A2 notes.",
        required=True,
        source_platform="Screaming Frog / SEMrush / GSC",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["errors", "warnings", "url"],
        related_metrics=["technical_fixes"],
    ),
    FileRequirement(
        requirement_id="ai_visibility",
        category="AI Visibility",
        display_name="AI Visibility Overview",
        suggested_filename="ai_visibility.xlsx",
        description="AI visibility score, mentions, and measurement week.",
        purpose="Drives Slides 9–12 AI visibility & Share of Voice.",
        required=False,
        source_platform="Visibility Suite",
        supported_formats=[".csv", ".xlsx", ".pdf"],
        expected_columns=["ai visibility score", "mentions", "measurement date"],
        related_metrics=["ai_visibility", "ai_share_of_voice"],
    ),
    FileRequirement(
        requirement_id="competitor_share_of_voice",
        category="Competitor Analysis",
        display_name="Share of Voice",
        suggested_filename="share_of_voice.xlsx",
        description="Competitor set comparison for organic & AI share.",
        purpose="Drives Slide 13 AI Share of Voice table.",
        required=False,
        source_platform="Visibility Suite / SEMrush",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["brand", "competitor", "visibility"],
        related_metrics=["ai_share_of_voice"],
    ),
    FileRequirement(
        requirement_id="content_performance",
        category="Content Performance",
        display_name="Content Optimization Log",
        suggested_filename="content_optimization.xlsx",
        description="List of delivered on-page and off-page optimizations.",
        purpose="Drives Slide 14 work completed table.",
        required=False,
        source_platform="ClickUp / Quarterly Reports",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["task", "category", "total"],
        related_metrics=["work_completed_total"],
    ),
    FileRequirement(
        requirement_id="local_seo_gbp",
        category="Local SEO",
        display_name="Google Business Profile",
        suggested_filename="google_business_profile.xlsx",
        description="GBP posts, views, and local ranking insights.",
        purpose="Conditional local SEO section.",
        required=False,
        source_platform="Google Business Profile",
        supported_formats=[".csv", ".xlsx"],
        expected_columns=["date", "posts", "views"],
        related_metrics=[],
    ),
]


def export_requirements() -> List[Dict[str, Any]]:
    return [asdict(r) for r in FILE_REQUIREMENTS]


def evaluate_checklist(uploaded_extractions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Match extracted files to requirements and compute completion percentage.

    Optional files never lower required completion percentage.
    """
    matched_ids = set()
    items: List[Dict[str, Any]] = []

    for req in FILE_REQUIREMENTS:
        matched_file = None
        for ext in uploaded_extractions:
            parsed = ext.get("parsed", {})
            fname = str(parsed.get("filename", "")).lower()
            expected_stem = req.suggested_filename.lower().replace(".xlsx", "")
            headers_lower = {str(h).lower() for h in parsed.get("headers", [])}
            for s in parsed.get("sheets", []):
                headers_lower.update(str(h).lower() for h in s.get("headers", []))
            matched_cols = [col for col in req.expected_columns if col in headers_lower]
            non_generic_hit = any(col != "date" for col in matched_cols)
            header_hit = non_generic_hit and len(matched_cols) >= 1
            if expected_stem in fname or header_hit:
                matched_file = parsed.get("filename")
                status = "DONE" if parsed.get("status", "OK") == "OK" and header_hit else "NEEDS REVIEW"
                matched_ids.add(req.requirement_id)
                items.append(
                    {
                        **asdict(req),
                        "status": status,
                        "uploaded_filename": matched_file,
                    }
                )
                break

        if matched_file is None:
            items.append(
                {
                    **asdict(req),
                    "status": "MISSING" if req.required else "OPTIONAL",
                    "uploaded_filename": None,
                }
            )

    req_total = sum(1 for i in items if i["required"])
    req_done = sum(1 for i in items if i["required"] and i["status"] == "DONE")
    req_missing = sum(1 for i in items if i["required"] and i["status"] == "MISSING")
    req_review = sum(1 for i in items if i["required"] and i["status"] == "NEEDS REVIEW")
    opt_done = sum(1 for i in items if not i["required"] and i["status"] == "DONE")
    pct = round((req_done / req_total) * 100.0, 1) if req_total > 0 else 100.0

    return {
        "required_total": req_total,
        "required_done": req_done,
        "required_missing": req_missing,
        "required_needs_review": req_review,
        "optional_done": opt_done,
        "completion_pct": pct,
        "ready_for_report": req_missing == 0 and req_review == 0,
        "items": items,
    }
