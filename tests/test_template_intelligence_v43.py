from backend.reporting.template_intelligence import get_template, list_templates


def test_template_profiles_available():
    templates = list_templates()
    assert len(templates) == 2
    std = get_template("standard_16_final")
    assert std is not None and std["slide_count"] == 16
    cmp = get_template("compact_10_11")
    assert cmp is not None and len(cmp["slides"]) < len(std["slides"])
    assert get_template("missing") is None
