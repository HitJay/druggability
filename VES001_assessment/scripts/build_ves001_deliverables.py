import csv
import os

OUT_DIR = "/das/user/QYJI/druggability/VES001_assessment/output"
os.makedirs(OUT_DIR, exist_ok=True)

ROWS = [
    {
        "entity": "VES001 (Vesper Bio, batch NIDE002-058-1)",
        "target_or_panel": "SORT1 (Human Sortilin)",
        "gene_symbol": "SORT1",
        "uniprot_id": "Q99523",
        "category": "Primary On-Target",
        "assay_method": "Grating-coupled interferometry (GCI)",
        "potency_or_result": "KD = 55.1 +/- 4.98 nM (kon = 1.55e6 M-1s-1, koff = 8.35e-2 s-1)",
        "exposure_compatibility": "Compatible (human MAD 450 mg BID unbound Cmax ~1.0-1.5 uM; plasma fu = 10.3%)",
        "tier": "T1 (Confirmed On-Target)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324; PMID 42875454)",
    },
    {
        "entity": "VES001 (Vesper Bio, batch NIDE002-058-1)",
        "target_or_panel": "Sort1 (Rat Sortilin)",
        "gene_symbol": "Sort1",
        "uniprot_id": "O54861",
        "category": "Primary On-Target (Ortholog)",
        "assay_method": "Grating-coupled interferometry (GCI)",
        "potency_or_result": "KD = 60.6 +/- 15.4 nM (kon = 1.19e6 M-1s-1, koff = 6.46e-2 s-1)",
        "exposure_compatibility": "Compatible (rat 100 mg/kg PO plasma Cmax 29571 ng/mL, CSF 2175 ng/mL)",
        "tier": "T1 (Confirmed On-Target)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "PGRN-SORT1 PPI Inhibition (HEK293-FL)",
        "gene_symbol": "SORT1 / GRN",
        "uniprot_id": "Q99523 / P28799",
        "category": "On-Target Functional Blockade",
        "assay_method": "Flow cytometry competition assay",
        "potency_or_result": "IC50 = 4.424 +/- 4.498 uM; Ki = 2.121 +/- 2.106 uM",
        "exposure_compatibility": "Compatible at clinical MAD doses (plasma PGRN +30% to +49%, CSF +17-18%)",
        "tier": "T1 (Confirmed On-Target)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "SORCS1 (Human Vps10p family)",
        "gene_symbol": "SORCS1",
        "uniprot_id": "Q8WY21",
        "category": "Paralog Selectivity Screen",
        "assay_method": "GCI (Bio-Techne 3457-SR-050)",
        "potency_or_result": "No measurable binding",
        "exposure_compatibility": "Clean (no binding)",
        "tier": "Negative (Non-Binder)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324; MOESM1 Supp Fig 1)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "SORCS2 (Human Vps10p family)",
        "gene_symbol": "SORCS2",
        "uniprot_id": "Q96PQ0",
        "category": "Paralog Selectivity Screen",
        "assay_method": "GCI (Bio-Techne 4238-SR-050)",
        "potency_or_result": "No measurable binding",
        "exposure_compatibility": "Clean (no binding)",
        "tier": "Negative (Non-Binder)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324; MOESM1 Supp Fig 1)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "SORCS3 (Human Vps10p family)",
        "gene_symbol": "SORCS3",
        "uniprot_id": "Q9UPU3",
        "category": "Paralog Selectivity Screen",
        "assay_method": "GCI (Bio-Techne 3326-SR-050)",
        "potency_or_result": "No measurable binding",
        "exposure_compatibility": "Clean (no binding)",
        "tier": "Negative (Non-Binder)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324; MOESM1 Supp Fig 1)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "SORLA / SORL1 (Human Vps10p family)",
        "gene_symbol": "SORL1",
        "uniprot_id": "Q92673",
        "category": "Paralog Selectivity Screen",
        "assay_method": "GCI (Bio-Techne 9880-LA-050)",
        "potency_or_result": "No measurable binding",
        "exposure_compatibility": "Clean (no binding)",
        "tier": "Negative (Non-Binder)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324; MOESM1 Supp Fig 1)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "Eurofins SafetyScreen87-FR Panel (87 GPCRs, ion channels, enzymes, transporters)",
        "gene_symbol": "87-target panel",
        "uniprot_id": "Multiple",
        "category": "Broad Off-Target Pharmacology",
        "assay_method": "Radioligand binding & enzyme/transporter inhibition at 10 uM",
        "potency_or_result": "No inhibition or stimulation >50% across all 87 targets",
        "exposure_compatibility": "10 uM screen is ~7-10x above clinical MAD 450 mg BID unbound Cmax (~1.0-1.5 uM)",
        "tier": "Negative (No >50% hit at 10 uM)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324)",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "Eurofins CYP450 Panel (8 isozymes)",
        "gene_symbol": "CYP1A2/2B6/2C8/2C9/2C19/2D6/3A4/etc.",
        "uniprot_id": "Multiple",
        "category": "Metabolic / CYP Off-Target",
        "assay_method": "CYP450 enzyme inhibition panel at 10 uM",
        "potency_or_result": "No inhibition >50% across 8 CYP isozymes",
        "exposure_compatibility": "Clean at 10 uM (~7-10x clinical free Cmax)",
        "tier": "Negative (No >50% hit at 10 uM)",
        "epistemic_tag": "FACT",
        "source": "Klem et al., Nat Commun 2026 (PMC13669324)",
    },
    {
        "entity": "AF38469 (CHEMBL3098745; CID 72706115)",
        "target_or_panel": "Class-comparator NTIS1-pocket SORT1 inhibitor (ChEMBL + PubChem 100 assays)",
        "gene_symbol": "SORT1 vs NTR1/MMP12/ETA/ETB/AT1/EP1/PPARD/FFAR1/OPRD1/HDAC6",
        "uniprot_id": "Q99523 vs panel",
        "category": "Class Benchmark Off-Target",
        "assay_method": "ChEMBL & PubChem BioAssay (100 assays)",
        "potency_or_result": "Active only on human SORT1 (IC50 316-450 nM) and mouse Sort1 (IC50 210-220 nM); inactive on NTR1, HDAC6, SARS-CoV-2 3CLpro, and GPCR/MMP panel",
        "exposure_compatibility": "Supports class-level selectivity of NTIS1-pocket small molecules",
        "tier": "Class Benchmark (Clean)",
        "epistemic_tag": "OBS",
        "source": "ChEMBL CHEMBL3098745; PubChem CID 72706115",
    },
    {
        "entity": "VES001 (Vesper Bio)",
        "target_or_panel": "Other NTIS1-pocket SORT1 ligands (Neurotensin, proNGF/proBDNF, etc.)",
        "gene_symbol": "NTS / NGF / BDNF (displaced ligands, NOT bound by VES001)",
        "uniprot_id": "P30990 / P01138 / P23560",
        "category": "Indirect PPI Displacement on SORT1",
        "assay_method": "Competitive binding at SORT1 NTIS1 pocket (author acknowledgment in Peer Review QC5/QB6)",
        "potency_or_result": "Expected to competitively inhibit other NTIS1-dependent SORT1 ligands (e.g., neurotensin), while sparing NTIS1-independent binders (ApoB, ApoE, Trk receptors)",
        "exposure_compatibility": "Mechanistic consequence of SORT1 NTIS1 occupancy, NOT direct off-target binding by VES001",
        "tier": "Indirect PPI Effect (On-Target Pocket)",
        "epistemic_tag": "MECH",
        "source": "Klem et al., Nat Commun 2026 Peer Review File (MOESM3 QC5/QB6)",
    },
    {
        "entity": "Vesugen (SKU: VES-001; CAS 70280-31-4)",
        "target_or_panel": "Name Collision Exclusion (Lys-Glu-Asp tripeptide bioregulator)",
        "gene_symbol": "N/A",
        "uniprot_id": "N/A",
        "category": "Disambiguation / Exclusion",
        "assay_method": "Literature & vendor SKU cross-check",
        "potency_or_result": "Unrelated Khavinson tripeptide (C15H26N4O8, MW 390.39) sold under vendor SKU VES-001; distinct from Vesper Bio's VES001",
        "exposure_compatibility": "Excluded",
        "tier": "Excluded (Name Collision)",
        "epistemic_tag": "FACT",
        "source": "Vendor catalogs vs Klem et al., Nat Commun 2026",
    },
]

csv_path = os.path.join(OUT_DIR, "ves001_target_evidence.csv")
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
    w.writeheader()
    w.writerows(ROWS)
print("Wrote:", csv_path, len(ROWS), "rows")

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>VES-001 (Vesper Bio) Off-Target Protein Binding Search — RIC-424</title>
<style>
  :root {
    --nn-navy: #001965;
    --nn-teal: #00857C;
    --nn-red: #D9383A;
    --bg: #f7f9fc;
    --card: #ffffff;
    --border: #dce3ee;
    --text: #1c2434;
    --muted: #5a667a;
  }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 28px; line-height: 1.55; }
  .container { max-width: 1120px; margin: 0 auto; }
  .header { background: var(--nn-navy); color: #fff; padding: 24px 28px; border-radius: 10px; margin-bottom: 20px; }
  .header h1 { margin: 0 0 6px 0; font-size: 22px; }
  .header .meta { font-size: 13px; color: #cfd9ec; }
  .verdict-box { background: #e8f5f3; border-left: 5px solid var(--nn-teal); padding: 16px 20px; border-radius: 6px; margin-bottom: 20px; }
  .verdict-box h2 { margin: 0 0 8px 0; font-size: 16px; color: var(--nn-navy); }
  .warn-box { background: #fdf2f2; border-left: 5px solid var(--nn-red); padding: 14px 18px; border-radius: 6px; margin-bottom: 20px; font-size: 14px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 20px; margin-bottom: 20px; }
  .card h2 { margin-top: 0; font-size: 17px; color: var(--nn-navy); border-bottom: 2px solid var(--bg); padding-bottom: 8px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
  th, td { border: 1px solid var(--border); padding: 8px 10px; text-align: left; vertical-align: top; }
  th { background: #eef2f8; color: var(--nn-navy); font-weight: 600; }
  .tag { display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 600; }
  .tag-fact { background: #e0f2fe; color: #0369a1; }
  .tag-obs { background: #fef3c7; color: #92400e; }
  .tag-mech { background: #ede9fe; color: #5b21b6; }
  .tag-hyp { background: #fee2e2; color: #991b1b; }
  ul { margin: 8px 0; padding-left: 20px; }
  code { background: #eef2f8; padding: 2px 5px; border-radius: 3px; font-size: 12px; }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>VES-001 (Vesper Bio) — Off-Target Protein Binding Search</h1>
    <div class="meta">Jira: RIC-424 | Requester: ZHCO (Zheng Cao) | Analyst: QYJI | Date: 2026-12-03</div>
  </div>

  <div class="verdict-box">
    <h2>Executive Verdict (Bottom-Line Up Front)</h2>
    <p><strong>No direct off-target protein binders of VES-001 have been identified in public literature, patent disclosures, or screening databases to date.</strong>
    In the peer-reviewed preclinical and Phase 1 study (Klem et al., <em>Nature Communications</em> 2026; PMC13669324), VES-001 (batch <code>NIDE002-058-1</code>) bound human SORT1 (<em>K</em><sub>D</sub> = 55.1 nM) and rat Sort1 (<em>K</em><sub>D</sub> = 60.6 nM), showed <strong>zero measurable binding</strong> to all four other human Vps10p-family receptors (SorCS1, SorCS2, SorCS3, SorLA) by GCI, and produced <strong>no &gt;50% inhibition or stimulation</strong> across the 87-target Eurofins SafetyScreen87-FR panel or an 8-isozyme CYP450 panel at 10 &mu;M (~7&ndash;10&times; above clinical unbound <em>C</em><sub>max</sub>).</p>
    <p><strong>Two critical caveats for interpretation:</strong> (1) VES-001&rsquo;s exact chemical structure (SMILES / InChIKey) is <strong>not publicly disclosed</strong> in PubChem, ChEMBL, or the <em>Nat Commun</em> 2026 paper (encompassed within 10 Vesper Bio / Insusense patent families), which prevents <em>in silico</em> structure-based off-target docking/similarity fishing on the exact molecule; (2) while VES-001 itself does not bind other proteins, it occupies the <strong>neurotensin interaction site 1 (NTIS1)</strong> pocket of SORT1 and therefore <strong>competitively displaces other NTIS1-dependent endogenous SORT1 protein ligands</strong> (e.g., neurotensin, pro-neurotrophins) in addition to PGRN.</p>
  </div>

  <div class="warn-box">
    <strong>Name Collision Warning:</strong> Commercial peptide vendor catalogs list an unrelated Khavinson tripeptide bioregulator (<strong>Vesugen</strong>, Lys-Glu-Asp, CAS 70280-31-4, MW 390.39) under SKU <code>VES-001</code>. That peptide is completely unrelated to Vesper Bio&rsquo;s small-molecule sortilin inhibitor VES001 / VES-001.
  </div>

  <div class="card">
    <h2>1. Compound Identity &amp; Public Database Coverage</h2>
    <table>
      <tr><th>Property</th><th>Value</th><th>Tag</th></tr>
      <tr><td>Clinical / Research Name</td><td>VES001 / VES-001 (batch <code>NIDE002-058-1</code>), Vesper Bio ApS (formerly Insusense ApS)</td><td><span class="tag tag-fact">FACT</span></td></tr>
      <tr><td>Modality &amp; Pocket</td><td>Orally bioavailable, BBB-penetrant small molecule targeting the SORT1 Vps10p &beta;-propeller NTIS1 pocket</td><td><span class="tag tag-fact">FACT</span></td></tr>
      <tr><td>PubChem / ChEMBL Status</td><td>Not deposited (PUGREST.NotFound; ChEMBL 0 exact hits). Exact SMILES/InChIKey undisclosed.</td><td><span class="tag tag-fact">FACT</span></td></tr>
      <tr><td>Disclosed Patent Families (10)</td><td>WO 2022/157271 (Pyridine derivatives), WO 2022/223805, WO 2022/238565, WO 2023/031440 (2-Amino-5,5-dimethylhexanoic acid derivatives), WO 2023/161505 (Amino acid carbamates/ureas), WO 2024/047227, WO 2024/089049, WO 2024/184468, WO 2024/184469, WO 2024/184471</td><td><span class="tag tag-fact">FACT</span></td></tr>
      <tr><td>Human PK / Free Fraction</td><td><em>f</em><sub>u,plasma</sub> = 10.3 &plusmn; 0.6%. Phase 1 MAD 450 mg BID Day 7 total <em>C</em><sub>max</sub> = 4,966 ng/mL &rarr; unbound <em>C</em><sub>max,u</sub> &approx; 511 ng/mL (~1.0&ndash;1.5 &mu;M for ~350&ndash;500 Da MW). CSF/plasma total ratio 0.11&ndash;0.19.</td><td><span class="tag tag-fact">FACT</span></td></tr>
    </table>
  </div>

  <div class="card">
    <h2>2. Target &amp; Off-Target Evidence Matrix</h2>
    <table>
      <tr>
        <th>Target / Panel</th>
        <th>Category</th>
        <th>Assay &amp; Result</th>
        <th>Exposure / Relevance</th>
        <th>Tag</th>
      </tr>
      <tr>
        <td><strong>SORT1</strong> (Human, Q99523)<br><strong>Sort1</strong> (Rat, O54861)</td>
        <td>Primary On-Target</td>
        <td>GCI: Human <em>K</em><sub>D</sub> = 55.1 &plusmn; 4.98 nM; Rat <em>K</em><sub>D</sub> = 60.6 &plusmn; 15.4 nM.<br>PGRN-SORT1 flow cytometry: IC<sub>50</sub> = 4.42 &mu;M, <em>K</em><sub>i</sub> = 2.12 &mu;M.</td>
        <td>Clinical MAD 180/450 mg BID maintains plasma concentrations &gt; <em>K</em><sub>D</sub>; elevates plasma PGRN (+30&ndash;49%) &amp; CSF PGRN (+17&ndash;18%).</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>SORCS1, SORCS2, SORCS3, SORLA (SORL1)</strong></td>
        <td>Vps10p Paralog Family</td>
        <td>GCI direct binding against recombinant human SorCS1, SorCS2, SorCS3, SorLA: <strong>no measurable binding</strong>.</td>
        <td>Clean selectivity across all 4 non-SORT1 human Vps10p family members.</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>Eurofins SafetyScreen87-FR</strong> (87 targets)</td>
        <td>Broad Off-Target Pharmacology</td>
        <td>Tested at <strong>10 &mu;M</strong> across GPCRs, ion channels, enzymes, and transporters: <strong>no inhibition or stimulation &gt;50%</strong>.</td>
        <td>10 &mu;M is ~7&ndash;10&times; above clinical unbound <em>C</em><sub>max</sub> (~1.0&ndash;1.5 &mu;M); low risk of classical off-target pharmacology.</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>Eurofins CYP450 Panel</strong> (8 isozymes)</td>
        <td>Metabolic Enzymes</td>
        <td>Tested at <strong>10 &mu;M</strong> across 8 CYP isozymes: <strong>no inhibition &gt;50%</strong>.</td>
        <td>Low risk of direct CYP inhibition DDI at clinical exposures.</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>AF38469</strong> (CHEMBL3098745 / CID 72706115)</td>
        <td>Class Benchmark (NTIS1 pocket)</td>
        <td>ChEMBL &amp; PubChem (100 assays): active only on human SORT1 (IC<sub>50</sub> 316&ndash;450 nM) and mouse Sort1 (210&ndash;220 nM); inactive on NTR1, MMP12, ETA/ETB, AT1, EP1, PPAR&delta;, GPR40, DOR, HDAC6.</td>
        <td>Supports class-level selectivity of small-molecule NTIS1 sortilin inhibitors (including vs. neurotensin receptor NTR1).</td>
        <td><span class="tag tag-obs">OBS</span></td>
      </tr>
      <tr>
        <td><strong>Endogenous SORT1 NTIS1 Ligands</strong> (Neurotensin, proNGF/proBDNF, etc.)</td>
        <td>Indirect PPI Displacement (NOT direct drug binding)</td>
        <td>VES-001 binds the SORT1 NTIS1 pocket; authors explicitly acknowledge in Peer Review (QC5/QB6) that it is expected to affect other NTIS1-dependent SORT1 ligands, while sparing NTIS1-independent binders (ApoB, ApoE, Trk receptors).</td>
        <td>Important biological distinction: not an off-target binder of VES-001, but an on-target poly-ligand PPI consequence.</td>
        <td><span class="tag tag-mech">MECH</span></td>
      </tr>
    </table>
  </div>

  <div class="card">
    <h2>3. Data Gaps &amp; Recommendations</h2>
    <ul>
      <li><strong>Raw SafetyScreen87 sub-50% values:</strong> The paper reports a &gt;50% threshold without listing individual 20&ndash;49% values or the exact 87-target list in the supplement.</li>
      <li><strong>Undisclosed structure:</strong> Without the exact SMILES from Vesper Bio&rsquo;s patent markush claims (e.g., WO 2023/031440), <em>in silico</em> similarity closure and proteome-wide docking cannot be performed on VES-001 itself.</li>
      <li><strong>Practical takeaway for ZHCO:</strong> Based on all available experimental evidence, VES-001 is clean against Vps10p paralogs, SafetyScreen87, and CYP450s at 10 &mu;M; any secondary biological effects beyond PGRN-SORT1 are more likely mediated via <strong>on-target displacement of other NTIS1-pocket SORT1 ligands</strong> (e.g., neurotensin, pro-neurotrophins) than via off-target protein binding.</li>
    </ul>
  </div>
</div>
</body>
</html>
"""

html_path = os.path.join(OUT_DIR, "ves001_offtarget_search_report.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
print("Wrote:", html_path)
