"""Tests for v5.13.0 dynamic Cogwheel semantic badge recoloring."""

from backend.integrations.google_slides_adapter import BADGE_PALETTE, build_badge_color_requests
from backend.reporting.pptx_exporter import GREEN, GREEN_BG, NEUTRAL_BG, RED, RED_BG


def test_build_badge_color_requests_recolors_by_direction():
    pres = {
        "slides": [
            {
                "objectId": "p2",
                "pageElements": [
                    {
                        "objectId": "b_up",
                        "shape": {
                            "shapeProperties": {
                                "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": {"red": 1, "green": 0, "blue": 0}}}}
                            },
                            "text": {"textElements": [{"textRun": {"content": "▲ +14.00 pts"}}]},
                        },
                    },
                    {
                        "objectId": "b_dn",
                        "shape": {
                            "shapeProperties": {
                                "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": {"red": 0, "green": 1, "blue": 0}}}}
                            },
                            "text": {"textElements": [{"textRun": {"content": "▼ −44.9%"}}]},
                        },
                    },
                    {
                        "objectId": "b_neu",
                        "shape": {
                            "shapeProperties": {
                                "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": {"red": 0, "green": 1, "blue": 0}}}}
                            },
                            "text": {"textElements": [{"textRun": {"content": "● Snapshot"}}]},
                        },
                    },
                ],
            }
        ]
    }
    reqs = build_badge_color_requests(pres)
    assert len(reqs) == 6  # 3 pills * (bg + fg)

    by_id = {}
    for r in reqs:
        if "updateShapeProperties" in r:
            oid = r["updateShapeProperties"]["objectId"]
            by_id.setdefault(oid, {})["bg"] = r["updateShapeProperties"]["shapeProperties"]["shapeBackgroundFill"]["solidFill"]["color"]["rgbColor"]
        elif "updateTextStyle" in r:
            oid = r["updateTextStyle"]["objectId"]
            by_id.setdefault(oid, {})["fg"] = r["updateTextStyle"]["style"]["foregroundColor"]["opaqueColor"]["rgbColor"]

    assert by_id["b_up"] == BADGE_PALETTE["better"]
    assert by_id["b_dn"] == BADGE_PALETTE["worse"]
    assert by_id["b_neu"] == BADGE_PALETTE["neutral"]


def test_pptx_exporter_uses_exact_cogwheel_badge_palette():
    assert str(GREEN) == "2E6100"
    assert str(GREEN_BG) == "E6F0DC"
    assert str(RED) == "A63A00"
    assert str(RED_BG) == "F9E3D8"
    assert str(NEUTRAL_BG) == "ECEBF2"
