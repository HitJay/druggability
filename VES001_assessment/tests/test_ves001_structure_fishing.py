"""Unit tests verifying VES-001 (SORT1-IN-5) structure-based similarity & off-target fishing artifacts."""
import csv
import json
import os

BASE = "/das/user/QYJI/druggability/VES001_assessment"
S2_JSON = os.path.join(BASE, "data", "s2_similarity_closure.json")
S4_JSON = os.path.join(BASE, "data", "s4_vina_results.json")
CSV_PATH = os.path.join(BASE, "output", "ves001_structure_offtarget_candidates.csv")
HTML_PATH = os.path.join(BASE, "output", "ves001_structure_offtarget_report.html")

ALLOWED_LAYERS = {"anchor", "computed-md", "computed-dock", "computed-negative", "skipped", "untested"}
ALLOWED_TAGS = {"FACT", "OBS", "MECH", "HYP"}
ALLOWED_TIERS = {"T1", "T2", "T3", "T4", "Negative", "Artifact"}


def test_files_exist():
    for p in [S2_JSON, S4_JSON, CSV_PATH, HTML_PATH]:
        assert os.path.isfile(p) and os.path.getsize(p) > 200, f"Missing or empty: {p}"


def test_sort1_anchor_gate_and_salt_bridge():
    with open(S4_JSON) as f:
        s4 = {r["gene"]: r for r in json.load(f)}
    assert "SORT1" in s4
    s1 = s4["SORT1"]
    assert s1["gate_pass"] is True
    assert s1["native_redock_centroid_shift_A"] < 3.0
    assert s1["ves001_mean_score_kcal"] <= -7.5
    c = s1["sort1_arg292_contact"]
    assert c is not None and c["min_dist_A"] < 3.5


def test_csv_schema_capped_vocabulary_and_artifacts():
    with open(CSV_PATH, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 10
    by_gene = {r["target_gene"]: r for r in rows}

    # Capped vocabulary check
    for r in rows:
        assert r["layer"] in ALLOWED_LAYERS, f"Illegal layer: {r['layer']}"
        assert r["epistemic_tag"] in ALLOWED_TAGS, f"Illegal tag: {r['epistemic_tag']}"
        assert r["tier"] in ALLOWED_TIERS, f"Illegal tier: {r['tier']}"
        assert "computed-positive" not in r["layer"].lower()

    # Primary on-target anchor
    assert by_gene["SORT1"]["tier"] == "T1"
    assert by_gene["SORT1"]["layer"] == "anchor"

    # Audited database/catalog artifacts must NOT be promoted to T1/T2
    for art in ["KHK", "NTS", "EGFR"]:
        assert art in by_gene, f"Missing audited artifact {art}"
        assert by_gene[art]["tier"] == "Artifact", f"{art} must be tier Artifact"


def test_html_self_contained_and_english_verdict():
    with open(HTML_PATH, encoding="utf-8") as f:
        text = f.read()
    assert "VES-001 (SORT1-IN-5)" in text
    assert "69.8" in text
    assert "ARG292" in text
    assert "computed-positive" not in text.lower()
    # Self-contained: no external CDN script/stylesheet links
    assert "https://cdn." not in text
    assert "unpkg.com" not in text
