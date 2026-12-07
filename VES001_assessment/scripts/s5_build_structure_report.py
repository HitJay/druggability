"""Step 5: Build the integrated structure-based similarity & off-target fishing CSV
and self-contained English HTML report for VES-001 (SORT1-IN-5).
"""
import csv
import html
import json
import os
from datetime import datetime

DATA_DIR = "/das/user/QYJI/druggability/VES001_assessment/data"
OUT_DIR = "/das/user/QYJI/druggability/VES001_assessment/output"
os.makedirs(OUT_DIR, exist_ok=True)

CSV_PATH = os.path.join(OUT_DIR, "ves001_structure_offtarget_candidates.csv")
HTML_PATH = os.path.join(OUT_DIR, "ves001_structure_offtarget_report.html")

with open(os.path.join(DATA_DIR, "s2_similarity_closure.json")) as f:
    S2 = json.load(f)
with open(os.path.join(DATA_DIR, "s4_vina_results.json")) as f:
    S4 = json.load(f)

VINA_BY_GENE = {r["gene"]: r for r in S4}

ROWS = [
    {
        "target_gene": "SORT1",
        "target_name": "Sortilin (Vps10p domain, NTIS1 pocket)",
        "uniprot_id": "Q99523",
        "category": "Primary On-Target (Anchor)",
        "layer": "anchor",
        "max_ecfp4_tc": "0.596 (CID 167496467, PubChem/US20250268854); 0.373 (CHEMBL4741088)",
        "measured_or_neighbor_potency": "VES-001 GCI KD = 55.1 nM (human), 60.6 nM (rat); PGRN-SORT1 IC50 = 4.42 uM",
        "vina_gate": f"PASS (4N7E, shift={VINA_BY_GENE['SORT1']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['SORT1']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['SORT1']['native_redock_score_kcal']} (d={VINA_BY_GENE['SORT1']['delta_ves001_minus_native_kcal']:+.2f})",
        "exposure_compatibility": "Compatible (MAD 450 mg BID free Cmax ~1.0-1.5 uM; ~18-27x KD)",
        "tier": "T1",
        "epistemic_tag": "FACT",
        "rationale_and_source": "Confirmed primary target (Klem et al. Nat Commun 2026). Docked VES-001 carboxylate forms 3.09 A salt bridge to ARG292:NH2 in 4N7E NTIS1 pocket.",
    },
    {
        "target_gene": "SORCS1 / SORCS2 / SORCS3 / SORL1",
        "target_name": "Vps10p-family paralogs (4 human receptors)",
        "uniprot_id": "Q8WY21 / Q96PQ0 / Q9UPU3 / Q92673",
        "category": "Paralog Selectivity (Experimental Negative)",
        "layer": "computed-negative",
        "max_ecfp4_tc": "N/A (tested directly with VES-001)",
        "measured_or_neighbor_potency": "No measurable binding by GCI",
        "vina_gate": "Not required (direct experimental negative)",
        "vina_ves001_vs_native_kcal": "N/A",
        "exposure_compatibility": "Clean (no binding)",
        "tier": "Negative",
        "epistemic_tag": "FACT",
        "rationale_and_source": "Direct GCI binding screen in Klem et al. Nat Commun 2026 (PMC13669324, MOESM1 Supp Fig 1).",
    },
    {
        "target_gene": "SafetyScreen87 + CYP450 (8 isozymes)",
        "target_name": "87 GPCRs/channels/enzymes/transporters + 8 CYP450s (incl. NTSR1)",
        "uniprot_id": "Multiple",
        "category": "Broad Off-Target Pharmacology (Experimental Negative)",
        "layer": "computed-negative",
        "max_ecfp4_tc": "N/A (tested directly with VES-001)",
        "measured_or_neighbor_potency": "No >50% inhibition or stimulation at 10 uM",
        "vina_gate": "Not required (direct experimental negative)",
        "vina_ves001_vs_native_kcal": "N/A",
        "exposure_compatibility": "Clean at 10 uM (~7-10x clinical unbound Cmax)",
        "tier": "Negative",
        "epistemic_tag": "FACT",
        "rationale_and_source": "Eurofins SafetyScreen87-FR and CYP450 panels reported in Klem et al. Nat Commun 2026 (PMC13669324).",
    },
    {
        "target_gene": "KHK",
        "target_name": "Ketohexokinase (KHK-C / KHK-A)",
        "uniprot_id": "P50053",
        "category": "Database Misannotation Artifact (Audited & Excluded)",
        "layer": "computed-negative",
        "max_ecfp4_tc": "0.661 (CID 167496405, chroman-6-yl isomer)",
        "measured_or_neighbor_potency": "PubChem AID 2202295 lists 0.279/0.296 uM — MISATTRIBUTED (Gilead US12410160-B2 spiro-hydantoin series)",
        "vina_gate": f"PASS (6W0Z, shift={VINA_BY_GENE['KHK']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['KHK']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['KHK']['native_redock_score_kcal']} (d={VINA_BY_GENE['KHK']['delta_ves001_minus_native_kcal']:+.2f}; 4.01 A off-center)",
        "exposure_compatibility": "Excluded (database artifact + poor docking localization)",
        "tier": "Artifact",
        "epistemic_tag": "FACT",
        "rationale_and_source": "Audit of AID 2202295 (BindingDB_13229_1) shows US12410160-B2 claims Gilead spiro-benzofuran-imidazolidinedione KHK inhibitors; CID 167496405 is a Vesper Bio SORT1 isomer mislinked during BindingDB patent ingestion. Docking in 6W0Z confirms 4.01 A displacement from native PF-06835919.",
    },
    {
        "target_gene": "NTS",
        "target_name": "Neurotensin (endogenous peptide ligand, not a receptor)",
        "uniprot_id": "P30990",
        "category": "Database Misannotation Artifact (Audited & Excluded)",
        "layer": "computed-negative",
        "max_ecfp4_tc": "0.596 (CID 167496467) across 11 Vesper Bio analogs (Tc 0.35-0.60)",
        "measured_or_neighbor_potency": "PubChem AID 2202264 IC50 = 0.28-1.38 uM (actually [3H]-NT displacement from h-Sortilin)",
        "vina_gate": "N/A (assay target is SORT1, not NTS peptide)",
        "vina_ves001_vs_native_kcal": "N/A",
        "exposure_compatibility": "On-target SORT1 NTIS1 competition (not direct binding to NTS)",
        "tier": "Artifact",
        "epistemic_tag": "FACT",
        "rationale_and_source": "Audit of AID 2202264 (US20250268854-A1) confirms the assay measures displacement of [3H]-neurotensin binding to h-Sortilin (SORT1); PubChem automated curation misassigned the radioligand gene NTS (P30990) as the target.",
    },
    {
        "target_gene": "EGFR",
        "target_name": "Epidermal growth factor receptor",
        "uniprot_id": "P00533",
        "category": "Vendor Catalog Noise Artifact (Audited & Excluded)",
        "layer": "skipped",
        "max_ecfp4_tc": "0.000 (no EGFR ligands in ChEMBL/PubChem similarity closure)",
        "measured_or_neighbor_potency": "TargetMol T201789 datasheet auto-tag only; zero experimental data",
        "vina_gate": f"FAIL (4HJO, shift={VINA_BY_GENE['EGFR']['native_redock_centroid_shift_A']} A; VES-001 4.54 A off-center)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['EGFR']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['EGFR']['native_redock_score_kcal']} (unvalidated gate)",
        "exposure_compatibility": "Excluded (no chemical or experimental basis)",
        "tier": "Artifact",
        "epistemic_tag": "OBS",
        "rationale_and_source": "TargetMol T201789 datasheet lists 'EGFR, Neurotensin Receptor' with no citation or IC50. VES-001 lacks any kinase hinge-binding pharmacophore and shows zero EGFR-active neighbors.",
    },
    {
        "target_gene": "PRMT5",
        "target_name": "Protein arginine N-methyltransferase 5 / MEP50 complex",
        "uniprot_id": "O14744",
        "category": "Low-Similarity Substructure Neighbor (Exploratory)",
        "layer": "computed-dock",
        "max_ecfp4_tc": "0.342 (CHEMBL5878598, isochroman fragment only)",
        "measured_or_neighbor_potency": "Neighbor IC50 = 230-270 nM (large tetrahydroisoquinoline-hydantoin scaffold)",
        "vina_gate": f"PASS (4X61+SAM, shift={VINA_BY_GENE['PRMT5']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['PRMT5']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['PRMT5']['native_redock_score_kcal']} (d={VINA_BY_GENE['PRMT5']['delta_ves001_minus_native_kcal']:+.2f})",
        "exposure_compatibility": "Unlikely (Tc 0.34 fragment-only; +2.07 kcal/mol weaker than EPZ015666)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "ChEMBL isochroman substructure hit; lacks the tetrahydroisoquinoline cation-pi & urea/hydantoin pharmacophore required for SAM-cooperative PRMT5 inhibition. Docked score is 2.07 kcal/mol worse than native 3XV.",
    },
    {
        "target_gene": "MGLL",
        "target_name": "Monoglyceride lipase",
        "uniprot_id": "Q99685",
        "category": "Low-Similarity Substructure Neighbor (Exploratory)",
        "layer": "computed-dock",
        "max_ecfp4_tc": "0.271 (CHEMBL6021331, isochroman-amide fragment only)",
        "measured_or_neighbor_potency": "Neighbor pChEMBL = 7.11 (~78 nM)",
        "vina_gate": f"PASS (5ZUN, shift={VINA_BY_GENE['MGLL']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['MGLL']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['MGLL']['native_redock_score_kcal']} (d={VINA_BY_GENE['MGLL']['delta_ves001_minus_native_kcal']:+.2f})",
        "exposure_compatibility": "Unlikely (Tc 0.27; +3.73 kcal/mol weaker than native 9JX)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "Hydrophobic lipid channel yields negative Vina scores across lipophilic ligands (-13.40 native vs -9.67 VES-001; large +3.73 kcal/mol deficit). Zwitterionic polarity disfavors deep lipid-tunnel occupancy.",
    },
    {
        "target_gene": "PIR",
        "target_name": "Pirin",
        "uniprot_id": "O00625",
        "category": "Low-Similarity Substructure Neighbor (Exploratory)",
        "layer": "computed-dock",
        "max_ecfp4_tc": "0.299 (CHEMBL4063438, isochroman-amide fragment only)",
        "measured_or_neighbor_potency": "Neighbor Kd = 27 nM (large quinoline-bis-amide)",
        "vina_gate": f"PASS (5JCT+Fe, shift={VINA_BY_GENE['PIR']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['PIR']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['PIR']['native_redock_score_kcal']} (d={VINA_BY_GENE['PIR']['delta_ves001_minus_native_kcal']:+.2f})",
        "exposure_compatibility": "Unlikely (Tc 0.30; +4.08 kcal/mol weaker than native 6JQ)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "Large +4.08 kcal/mol docking deficit vs co-crystal ligand 6JQ in 5JCT; no pharmacophore overlap beyond the peripheral benzopyran ring.",
    },
    {
        "target_gene": "PYGL",
        "target_name": "Glycogen phosphorylase, liver form",
        "uniprot_id": "P06737",
        "category": "Low-Similarity Substructure Neighbor (Exploratory)",
        "layer": "skipped",
        "max_ecfp4_tc": "0.307 (CHEMBL475639, 5,5-dimethylhexanoic tail only)",
        "measured_or_neighbor_potency": "Neighbor IC50 = 25-311 nM (large naphthyl-diarylurea allosteric inhibitor)",
        "vina_gate": f"FAIL (2ATI dimer interface, shift={VINA_BY_GENE['PYGL']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['PYGL']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['PYGL']['native_redock_score_kcal']} (unvalidated gate)",
        "exposure_compatibility": "Unlikely (Tc 0.31; lacks diarylurea allosteric core)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "Shares only the terminal 2-amino-5,5-dimethylhexanoic acid tail with CHEMBL475639; lacks the rigid naphthalene-urea core required for PYGL dimer-interface binding. 2ATI redock gate failed (4.48 A symmetry hop).",
    },
    {
        "target_gene": "KLKB1",
        "target_name": "Plasma kallikrein",
        "uniprot_id": "P03952",
        "category": "Low-Similarity Substructure Neighbor (Exploratory)",
        "layer": "skipped",
        "max_ecfp4_tc": "0.295 (CHEMBL6065407, isochroman fragment only)",
        "measured_or_neighbor_potency": "Neighbor pChEMBL = 6.26 (~550 nM)",
        "vina_gate": f"FAIL (5TJX macrocycle, shift={VINA_BY_GENE['KLKB1']['native_redock_centroid_shift_A']} A)",
        "vina_ves001_vs_native_kcal": f"{VINA_BY_GENE['KLKB1']['ves001_mean_score_kcal']} vs {VINA_BY_GENE['KLKB1']['native_redock_score_kcal']} (unvalidated gate)",
        "exposure_compatibility": "Unlikely (Tc 0.30; lacks S1 basic amidine/pyrazole warhead)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "Fragment-only ChEMBL match; 5TJX macrocycle redock gate failed (3.31 A). VES-001 zwitterion lacks the strongly basic P1 guanidine/amidine needed for serine protease S1 pocket recognition.",
    },
    {
        "target_gene": "SLC22A6 / SLC22A8 / SLC22A11 / ABCC2",
        "target_name": "Renal/hepatic organic anion transporters (OAT1, OAT3, OAT4, MRP2)",
        "uniprot_id": "Q4U2R8 / Q8TCC7 / Q9NSA0 / Q92887",
        "category": "Carboxylic-Acid Class Transporter Watchlist (ADME/DDI)",
        "layer": "untested",
        "max_ecfp4_tc": "0.237 (ChEMBL carboxylic-acid substructure neighbors)",
        "measured_or_neighbor_potency": "Neighbors pChEMBL 4.24-5.21 (6-58 uM); not tested for VES-001 in public domain",
        "vina_gate": "Untested (no drug-bound co-crystal gate)",
        "vina_ves001_vs_native_kcal": "N/A",
        "exposure_compatibility": "Low-to-moderate DDI watch at 1-1.5 uM free Cmax (ADME/renal clearance, not pharmacology off-target)",
        "tier": "T4",
        "epistemic_tag": "HYP",
        "rationale_and_source": "Standard carboxylic-acid/zwitterion transporter class consideration (OAT1/OAT3/MRP2) noted in ChEMBL low-Tc neighborhood; relevant only to renal DDI profiling, not direct CNS off-target pharmacology.",
    },
]

FIELDNAMES = list(ROWS[0].keys())
with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDNAMES)
    w.writeheader()
    w.writerows(ROWS)

print(f"Wrote CSV ({len(ROWS)} rows) -> {CSV_PATH}")


def badge(text, cls):
    return f'<span class="badge {cls}">{html.escape(str(text))}</span>'


def tier_badge(t):
    m = {"T1": "b-green", "Negative": "b-teal", "Artifact": "b-red", "T4": "b-gray"}
    return badge(t, m.get(t, "b-gray"))


def tag_badge(t):
    m = {"FACT": "b-navy", "OBS": "b-teal", "MECH": "b-blue", "HYP": "b-amber"}
    return badge(t, m.get(t, "b-gray"))


rows_html = []
for r in ROWS:
    rows_html.append(
        "<tr>"
        f"<td><strong>{html.escape(r['target_gene'])}</strong><br><span class='muted'>{html.escape(r['target_name'])}</span><br><span class='mono'>{html.escape(r['uniprot_id'])}</span></td>"
        f"<td>{tier_badge(r['tier'])}<br>{tag_badge(r['epistemic_tag'])}<br><span class='mono'>{html.escape(r['layer'])}</span></td>"
        f"<td>{html.escape(r['max_ecfp4_tc'])}</td>"
        f"<td>{html.escape(r['measured_or_neighbor_potency'])}</td>"
        f"<td>{html.escape(r['vina_gate'])}<br><span class='mono'>{html.escape(r['vina_ves001_vs_native_kcal'])}</span></td>"
        f"<td>{html.escape(r['exposure_compatibility'])}</td>"
        f"<td>{html.escape(r['rationale_and_source'])}</td>"
        "</tr>"
    )

dock_rows_html = []
for d in S4:
    gate_cls = "b-green" if d["gate_pass"] else "b-red"
    gate_txt = "PASS" if d["gate_pass"] else "FAIL"
    extra_txt = ""
    if "sort1_arg292_contact" in d and d["sort1_arg292_contact"]:
        c = d["sort1_arg292_contact"]
        extra_txt = f"Salt bridge: {c['ligand_atom']} - {c['receptor_atom']} = {c['min_dist_A']} A"
    dock_rows_html.append(
        "<tr>"
        f"<td><strong>{html.escape(d['gene'])}</strong> ({html.escape(d['pdb_id'])})</td>"
        f"<td>{html.escape(d['role'])}</td>"
        f"<td>{html.escape(d['native_ligand'])}</td>"
        f"<td>{badge(gate_txt, gate_cls)} ({d['native_redock_centroid_shift_A']} A)</td>"
        f"<td class='mono'>{d['native_redock_score_kcal']}</td>"
        f"<td class='mono'>{d['ves001_mean_score_kcal']} +/- {d['ves001_sd_kcal']}</td>"
        f"<td class='mono'>{d['delta_ves001_minus_native_kcal']:+.2f}</td>"
        f"<td class='mono'>{d['ves001_centroid_to_native_A']} A</td>"
        f"<td>{html.escape(extra_txt)}</td>"
        "</tr>"
    )

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VES-001 (SORT1-IN-5) Structure-Based Similarity &amp; Off-Target Fishing Report</title>
<style>
  :root {{
    --nn-navy: #001965;
    --nn-teal: #00857C;
    --nn-red: #D9383A;
    --nn-bg: #F6F8FB;
    --nn-card: #FFFFFF;
    --nn-border: #DCE3EE;
    --nn-text: #1B2432;
    --nn-muted: #5A677D;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px 36px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--nn-bg); color: var(--nn-text); line-height: 1.5;
    font-size: 14px;
  }}
  .container {{ max-width: 1360px; margin: 0 auto; }}
  .header {{
    background: linear-gradient(135deg, var(--nn-navy) 0%, #0A2E8A 100%);
    color: #fff; padding: 26px 30px; border-radius: 10px; margin-bottom: 22px;
  }}
  .header h1 {{ margin: 0 0 8px 0; font-size: 24px; letter-spacing: 0.2px; }}
  .header .sub {{ opacity: 0.9; font-size: 13.5px; }}
  .verdict-box {{
    background: #FFFFFF; border-left: 6px solid var(--nn-teal);
    padding: 18px 22px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,25,101,0.06);
    margin-bottom: 22px;
  }}
  .verdict-box h2 {{ margin: 0 0 8px 0; color: var(--nn-navy); font-size: 17px; }}
  .grid-4 {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px; margin-bottom: 22px;
  }}
  .kpi {{
    background: var(--nn-card); border: 1px solid var(--nn-border);
    border-radius: 8px; padding: 14px 16px;
  }}
  .kpi .lbl {{ font-size: 11.5px; text-transform: uppercase; color: var(--nn-muted); letter-spacing: 0.5px; }}
  .kpi .val {{ font-size: 20px; font-weight: 700; color: var(--nn-navy); margin-top: 4px; }}
  .kpi .note {{ font-size: 12px; color: var(--nn-muted); margin-top: 4px; }}
  .card {{
    background: var(--nn-card); border: 1px solid var(--nn-border);
    border-radius: 8px; padding: 20px 22px; margin-bottom: 20px;
  }}
  .card h2 {{
    margin: 0 0 12px 0; font-size: 16.5px; color: var(--nn-navy);
    border-bottom: 2px solid #EEF2F8; padding-bottom: 6px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.8px; }}
  th {{
    background: #EFF3FA; color: var(--nn-navy); text-align: left;
    padding: 9px 10px; border-bottom: 2px solid var(--nn-border); font-weight: 600;
  }}
  td {{ padding: 9px 10px; border-bottom: 1px solid #EAEEF5; vertical-align: top; }}
  tr:hover td {{ background: #FAFBFD; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11.8px; color: #2F3E55; }}
  .muted {{ color: var(--nn-muted); font-size: 12px; }}
  .badge {{
    display: inline-block; padding: 2px 7px; border-radius: 4px;
    font-size: 11px; font-weight: 600; margin: 1px 2px 2px 0;
  }}
  .b-green {{ background: #E3F6EF; color: #0B6B4F; }}
  .b-teal {{ background: #E1F3F2; color: #00665F; }}
  .b-red {{ background: #FDEAEA; color: #B42326; }}
  .b-navy {{ background: #E6ECF8; color: #001965; }}
  .b-blue {{ background: #E8F1FC; color: #1956A8; }}
  .b-amber {{ background: #FEF5E4; color: #9A5B00; }}
  .b-gray {{ background: #EEF1F6; color: #4B5565; }}
  .callout-warn {{
    background: #FFF8F8; border-left: 4px solid var(--nn-red);
    padding: 12px 16px; border-radius: 6px; margin-top: 10px; font-size: 13px;
  }}
  ul {{ margin: 6px 0 6px 20px; padding: 0; }}
  li {{ margin-bottom: 5px; }}
  .footer {{ text-align: center; color: var(--nn-muted); font-size: 12px; margin-top: 24px; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>VES-001 (SORT1-IN-5) — Structure-Based Similarity &amp; Off-Target Fishing Screen</h1>
    <div class="sub">
      Jira: RIC-424 (Follow-up Round 2) &nbsp;|&nbsp; Requester: ZHCO (Cao Zheng) &nbsp;|&nbsp;
      Prepared: {datetime.now().strftime('%Y-%m-%d')} &nbsp;|&nbsp;
      Structure Verified: WO2024047227A1 Example 3 = CAS 3031580-91-0 (MSOH salt)
    </div>
  </div>

  <div class="verdict-box">
    <h2>Executive Verdict (Verdict-First)</h2>
    <p style="margin:0;">
      <strong>No credible direct off-target protein binder of VES-001 was identified</strong> by 2D similarity closure (ChEMBL + PubChem),
      SORT1 chemical-space profiling, or validation-gated 3D Vina docking.
      <strong>(1) Identity verified [FACT]:</strong> SORT1-IN-5 (CAS 3031580-91-0, WO2024047227A1 Example 3) matches VES-001's mesylate salt form,
      rat microdialysis formulation (20% SBE-&beta;-CD, 20 mg/mL, 100 mg/kg PO, 5 mL/kg), and MetaQuant probe in vitro recovery
      (<strong>69.8 &plusmn; 3.40%</strong>, identical to two decimal places) in Klem et al. <em>Nat Commun</em> 2026.
      <strong>(2) Sparse, clean chemical neighborhood [FACT]:</strong> Zero ChEMBL compounds share ECFP4 Tanimoto &ge; 0.50 (nearest = 0.415);
      in PubChem (&ge;80% similarity), all high-similarity active analogs (Tc 0.35–0.66) belong to Vesper Bio's own SORT1 patent series (US20250268854-A1).
      <strong>(3) Three database/catalog false positives audited and excluded [FACT]:</strong> PubChem AID 2202295 (<strong>KHK</strong>, BindingDB patent mislink to Gilead US12410160-B2),
      AID 2202264 (<strong>NTS</strong>, actually [<sup>3</sup>H]-neurotensin displacement from h-SORT1), and TargetMol's uncited <strong>EGFR</strong> tag.
      <strong>(4) Structure arm [OBS/MECH]:</strong> VES-001 reproduces the canonical SORT1 NTIS1 anchor pose in 4N7E (redock gate PASS, shift 0.12 &Aring;;
      VES-001 carboxylate forms a <strong>3.09 &Aring; salt bridge with ARG292:NH2</strong>), whereas all four gate-passing off-target pockets (KHK, PRMT5, MGLL, PIR)
      score 1.72–4.08 kcal/mol worse than their native co-crystal ligands.
    </p>
  </div>

  <div class="grid-4">
    <div class="kpi">
      <div class="lbl">Verified Freebase Identity</div>
      <div class="val">MW 305.42 Da</div>
      <div class="note">C<sub>18</sub>H<sub>27</sub>NO<sub>3</sub> &bull; (2S) zwitterion &bull; cLogP 3.13 &bull; TPSA 58.6 &Aring;&sup2; &bull; Fsp3 0.611</div>
    </div>
    <div class="kpi">
      <div class="lbl">ChEMBL / PubChem Closure</div>
      <div class="val">0 hits &ge; 0.50 Tc</div>
      <div class="note">ChEMBL max Tc = 0.415; PubChem exact CIDs 170973944 / 176007379 (0 assays)</div>
    </div>
    <div class="kpi">
      <div class="lbl">SORT1 4N7E Anchor Gate</div>
      <div class="val">PASS (0.12 &Aring;)</div>
      <div class="note">VES-001 = -7.96 kcal/mol &bull; ARG292 salt bridge = 3.09 &Aring;</div>
    </div>
    <div class="kpi">
      <div class="lbl">Audited DB False Positives</div>
      <div class="val">3 Excluded</div>
      <div class="note">KHK (BindingDB mislink) &bull; NTS (radioligand tag) &bull; EGFR (catalog noise)</div>
    </div>
  </div>

  <div class="card">
    <h2>1. Structure Identity Verification: SORT1-IN-5 &harr; VES-001 [FACT]</h2>
    <table>
      <thead>
        <tr><th>Verification Axis</th><th>Nat Commun 2026 (VES001, PMC13669324)</th><th>WO2024047227A1 / EP4580750A1 (Example 3) &amp; MCE/TargetMol</th><th>Match</th></tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Patent Family</strong></td>
          <td>Competing Interests lists WO 2024/047227 (EP 4580750 A1) assigned to Vesper Bio ApS as encompassing the VES001 chemical series.</td>
          <td>MCE (HY-159878) &amp; TargetMol (T201789) cite WO2024047227A1 for SORT1-IN-5 (compound 3, CAS 3031580-91-0).</td>
          <td>{badge("EXACT", "b-green")}</td>
        </tr>
        <tr>
          <td><strong>Salt Form &amp; Stereochemistry</strong></td>
          <td>Methods: "5 &mu;M VES001 in mesylate salt form (batch NIDE002-058-1)".</td>
          <td>Example 3: (S)-2-((isochroman-7-ylmethyl)amino)-5,5-dimethylhexanoic acid mesylate salt (C<sub>19</sub>H<sub>31</sub>NO<sub>6</sub>S, MW 401.53).</td>
          <td>{badge("EXACT", "b-green")}</td>
        </tr>
        <tr>
          <td><strong>Rat Oral Formulation</strong></td>
          <td>20% SBE-&beta;-CD in deionized water, 20 mg/mL, 100 mg/kg PO gavage, 5 mL/kg volume.</td>
          <td>20% SBE-&beta;-CD in deionized water, 20 mg/mL, 100 mg/kg PO gavage, 5 mL/kg volume (verbatim).</td>
          <td>{badge("EXACT", "b-green")}</td>
        </tr>
        <tr>
          <td><strong>Microdialysis Recovery</strong></td>
          <td>MetaQuant probe relative in vitro recovery: <strong>69.8 &plusmn; 3.40%</strong>.</td>
          <td>MetaQuant probe (4 mm EC20 membrane, aCSF) relative in vitro recovery: <strong>69.8 &plusmn; 3.40%</strong>.</td>
          <td>{badge("EXACT (2 d.p.)", "b-green")}</td>
        </tr>
      </tbody>
    </table>
    <p class="muted" style="margin-top:10px;">
      <strong>Canonical Freebase SMILES:</strong> <span class="mono">CC(C)(C)CC[C@H](NCc1ccc2c(c1)COCC2)C(=O)O</span> &nbsp;|&nbsp;
      <strong>Freebase InChIKey:</strong> <span class="mono">URPXDTIEIRWSCK-INIZCTEOSA-N</span> &nbsp;|&nbsp;
      <strong>Salt InChIKey:</strong> <span class="mono">VUGMMENCKLCERU-NTISSMGPSA-N</span> &nbsp;|&nbsp;
      <strong>Caveat:</strong> Official WHO INN / PubChem VES001 name-to-structure link has not yet been published; identity is established by cross-referencing the patent and peer-reviewed experimental datasets. Note also that MCE English copy ("limited oral bioavailability") is a mistranslation of the Chinese catalog phrase ("具有一定的口服生物利用度", i.e. measurable oral bioavailability).
    </p>
  </div>

  <div class="card">
    <h2>2. 2D Similarity Closure &amp; Database Artifact Audit [FACT]</h2>
    <ul>
      <li><strong>PubChem Exact &amp; 2D Neighborhood:</strong> Exact matches CID <strong>170973944</strong> (freebase, SureChEMBL patent records) and CID <strong>176007379</strong> (MSOH salt, SORT1-IN-5) have <strong>0 BioAssay records</strong>. At &ge;90% 2D similarity, 45 Vesper Bio patent analogs have 0 active BioAssays. Expanding to &ge;80% similarity (200 CIDs) surfaced 26 active CIDs, of which the 12 structurally closest (ECFP4 Tc 0.35–0.66) are all Vesper Bio 2-amino-5,5-dimethylhexanoic acid analogs from US20250268854-A1 (WO2023031440).</li>
      <li><strong>ChEMBL Similarity &amp; Substructure Closure:</strong> Zero ChEMBL molecules match at &ge;50% similarity (only 1 at 40%: CHEMBL5010823, Tc = 0.415, no protein activity). Targeted substructure mining of both pharmacophore halves (60 hits for 2-amino-5,5-dimethylhexanoic acid; 29 hits for isochroman-7-ylmethylamine) recovered <strong>Sortilin/Progranulin</strong> as the top matched human target (CHEMBL4741088 Tc=0.373, IC50=170 nM; CHEMBL4751566 Tc=0.349, IC50=90 nM; CHEMBL4752312 Tc=0.314, IC50=20 nM). All non-SORT1 human targets occurred only at low fragment similarity (Tc &le; 0.342).</li>
      <li><strong>ChEMBL SORT1 Chemical Space (34 unique ligands on CHEMBL4680051):</strong> None of the top 25 closest SORT1 inhibitors in ChEMBL carry any recorded off-target protein activity (0 off-target records), reflecting both clean selectivity of the amino-acid chemotype and limited public polypharmacology profiling.</li>
    </ul>
    <div class="callout-warn">
      <strong>Critical Audit — Three Public Database / Catalog False Positives Excluded:</strong>
      <ol style="margin:6px 0 0 18px; padding:0;">
        <li><strong>KHK (P50053) via PubChem AID 2202295:</strong> CID 167496405 (the chroman-6-yl isomer of VES-001, Tc = 0.661) is listed as active on KHK (0.279/0.296 &mu;M) under BindingDB_13229_1 (Gilead US12410160-B2). Direct inspection of US12410160-B2 proves its KHK inhibitors are spiro-benzofuran-imidazolidinedione pyrimidines (e.g. BDBM769416), wholly unrelated to 2-amino-5,5-dimethylhexanoic acid; CID 167496405 sits inside the Vesper Bio CID block (167496359–167496488) and was mislinked during BindingDB patent ingestion.</li>
        <li><strong>NTS (P30990) via PubChem AID 2202264:</strong> 11 Vesper Bio analogs (Tc 0.35–0.60) are annotated as active against gene <em>NTS</em> (0.28–1.38 &mu;M). The AID protocol confirms this is a <em>[<sup>3</sup>H]-neurotensin displacement SPA on human Sortilin (SORT1)</em> — NTS is the displaced radioligand, not an off-target binding partner.</li>
        <li><strong>EGFR (P00533) on TargetMol T201789 Datasheet:</strong> Listed without citation or potency; VES-001 lacks any kinase hinge-binding motif and has zero EGFR-active neighbors.</li>
      </ol>
    </div>
  </div>

  <div class="card">
    <h2>3. Validation-Gated 3D Vina Docking Arm (3-Run Independent Replicates, Exhaustiveness 16) [OBS/MECH]</h2>
    <table>
      <thead>
        <tr>
          <th>Target (PDB)</th><th>Role</th><th>Native Lig</th><th>Redock Gate (&lt;3.0 &Aring;)</th>
          <th>Native (kcal/mol)</th><th>VES-001 (kcal/mol)</th><th>&Delta;Score (VES&minus;Nat)</th><th>Centroid Dist</th><th>Key Geometry</th>
        </tr>
      </thead>
      <tbody>
        {''.join(dock_rows_html)}
      </tbody>
    </table>
    <p class="muted" style="margin-top:8px;">
      <strong>Method note:</strong> VES-001 was docked in its physiological pH 7.4 zwitterionic state (<span class="mono">CC(C)(C)CC[C@H]([NH2+]Cc1ccc2c(c1)COCC2)C(=O)[O-]</span>).
      Docking scores are relative ranking proxies within gate-passing pockets only — never absolute affinities or &Delta;G values.
      In every gate-passing non-SORT1 pocket, VES-001 scored 1.72 to 4.08 kcal/mol worse than the native co-crystal ligand, and in KHK (6W0Z) was displaced 4.01 &Aring; from the catalytic inhibitor core.
    </p>
  </div>

  <div class="card">
    <h2>4. Integrated Target Evidence &amp; Tiering Table (Direct Binding vs Artifacts vs Exploratory T4)</h2>
    <table>
      <thead>
        <tr>
          <th>Target / UniProt</th><th>Tier / Tag / Layer</th><th>2D Similarity (ECFP4 Tc)</th>
          <th>Measured / Neighbor Potency</th><th>3D Vina Gate &amp; Score</th><th>Exposure Compatibility (vs 1.0–1.5 &mu;M free C<sub>max</sub>)</th><th>Source &amp; Audit Rationale</th>
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
  </div>

  <div class="card">
    <h2>5. Limitations &amp; Recommended Next Steps</h2>
    <ul>
      <li><strong>Public chemical-space sparsity:</strong> Because the N-(benzopyranylmethyl)-2-amino-5,5-dimethylhexanoic acid chemotype is novel in public databases (0 ChEMBL compounds &ge; 0.50 Tc), 2D similarity closure cannot rule out untested protein families outside SafetyScreen87 (e.g., amino-acid transporters such as LAT1/SLC7A5 or organic anion transporters OAT1/OAT3/MRP2).</li>
      <li><strong>No MD or FEP run in this round:</strong> Because no candidate off-target pocket approached or beat its native ligand in validation-gated docking (all &Delta;Score &ge; +1.72 kcal/mol) and SafetyScreen87/CYP450/Vps10p paralogs are already experimentally clean at 10 &mu;M, escalating to pose-stability MD or FEP is not warranted unless a specific off-target hypothesis arises.</li>
      <li><strong>Remaining biological caveat (unchanged from Round 1):</strong> On-target occupancy of the SORT1 NTIS1 pocket still competitively displaces other endogenous NTIS1-dependent SORT1 ligands (neurotensin, pro-neurotrophins) alongside PGRN — this is an on-target poly-ligand mechanism, not direct off-target binding.</li>
    </ul>
  </div>

  <div class="footer">
    Generated by Hermes Druggability Pipeline &bull; Reproducible scripts in VES001_assessment/scripts/ &bull; Self-contained HTML (no external assets)
  </div>
</div>
</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(HTML)

print(f"Wrote HTML ({len(HTML)} bytes) -> {HTML_PATH}")
