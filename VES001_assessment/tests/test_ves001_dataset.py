import csv
import os

CSV_PATH = "/das/user/QYJI/druggability/VES001_assessment/output/ves001_target_evidence.csv"
HTML_PATH = "/das/user/QYJI/druggability/VES001_assessment/output/ves001_offtarget_search_report.html"


def test_outputs_exist():
    assert os.path.isfile(CSV_PATH)
    assert os.path.isfile(HTML_PATH)
    assert os.path.getsize(HTML_PATH) > 3000


def test_csv_schema_and_tags():
    with open(CSV_PATH, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 10
    valid_tags = {"FACT", "OBS", "MECH", "HYP"}
    for r in rows:
        assert r["epistemic_tag"] in valid_tags
        assert r["target_or_panel"].strip()
        assert r["tier"].strip()
    panels = {r["target_or_panel"] for r in rows}
    assert any("SafetyScreen87" in p for p in panels)
    assert any("SORLA" in p for p in panels)
    assert any("Vesugen" in r["entity"] for r in rows)
