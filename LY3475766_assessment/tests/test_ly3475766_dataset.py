import csv
import os

CSV_PATH = "/das/user/QYJI/druggability/LY3475766_assessment/output/ly3475766_epitope_receptor_summary.csv"
HTML_PATH = "/das/user/QYJI/druggability/LY3475766_assessment/output/ly3475766_lilrb2_pirb_analysis_report.html"


def test_outputs_exist():
    assert os.path.isfile(CSV_PATH)
    assert os.path.isfile(HTML_PATH)
    assert os.path.getsize(HTML_PATH) > 4000


def test_csv_schema_and_verdict():
    with open(CSV_PATH, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 6
    valid_tags = {"FACT", "OBS", "MECH", "HYP"}
    for r in rows:
        assert r["epistemic_tag"] in valid_tags
        assert r["interference_verdict"].strip()
    joined = " ".join(r["interference_verdict"] for r in rows)
    assert "CANNOT block free ANGPTL8" in joined
    assert "NO direct epitope overlap" in joined
