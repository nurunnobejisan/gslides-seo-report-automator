"""Tests for v5.14.0 automatic Slide layout auto-fit & narrow-pill protection."""

from backend.integrations.google_slides_adapter import build_layout_autofit_requests


def test_autofit_shortens_not_available_in_narrow_pill():
    pres = {
        "slides": [
            {
                "objectId": "p2",
                "pageElements": [
                    {
                        "objectId": "pill_na",
                        "size": {"width": {"magnitude": 1100000}, "height": {"magnitude": 270000}},
                        "transform": {"scaleX": 1.0, "scaleY": 1.0},
                        "shape": {
                            "text": {
                                "textElements": [
                                    {"textRun": {"content": "● NOT AVAILABLE", "style": {"fontSize": {"magnitude": 14}}}}
                                ]
                            }
                        },
                    }
                ],
            }
        ]
    }
    reqs = build_layout_autofit_requests(pres)
    assert len(reqs) == 3
    assert reqs[1]["insertText"]["text"] == "● N/A"


def test_autofit_scales_down_overflowing_single_line_text():
    pres = {
        "slides": [
            {
                "objectId": "p8",
                "pageElements": [
                    {
                        "objectId": "num_box",
                        "size": {"width": {"magnitude": 685800}, "height": {"magnitude": 381000}},  # ~54pt x 30pt
                        "transform": {"scaleX": 1.0, "scaleY": 1.0},
                        "shape": {
                            "text": {
                                "textElements": [
                                    {"textRun": {"content": "2,696", "style": {"fontSize": {"magnitude": 27}}}}
                                ]
                            }
                        },
                    }
                ],
            }
        ]
    }
    reqs = build_layout_autofit_requests(pres)
    assert len(reqs) == 1
    new_pt = reqs[0]["updateTextStyle"]["style"]["fontSize"]["magnitude"]
    assert 9.5 <= new_pt < 27
