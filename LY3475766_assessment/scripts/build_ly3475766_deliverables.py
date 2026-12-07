import csv
import os
from difflib import SequenceMatcher

DATA_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/data"
OUT_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/output"
os.makedirs(OUT_DIR, exist_ok=True)


def read_fasta(name):
    path = os.path.join(DATA_DIR, name)
    return "".join(l.strip() for l in open(path) if not l.startswith(">"))


hA8 = read_fasta("ANGPTL8_HUMAN_Q6UXH0.fasta")
mA8 = read_fasta("ANGPTL8_MOUSE_Q8R1L8.fasta")
lilrb2 = read_fasta("LILRB2_HUMAN_Q8N423.fasta")
pirb = read_fasta("PIRB_MOUSE_P97484.fasta")


def seq_id(s1, s2):
    assert len(s1) == len(s2)
    m = sum(a == b for a, b in zip(s1, s2))
    return m, len(s1), round(100.0 * m / len(s1), 1)


full_m, full_n, full_pct = seq_id(hA8, mA8)
ep_m, ep_n, ep_pct = seq_id(hA8[38:49], mA8[38:49])          # aa 39-49 (LY3475766 core HDX-MS epitope)
ep_ext_m, ep_ext_n, ep_ext_pct = seq_id(hA8[31:55], mA8[31:55])  # aa 32-55 (N-term LPLi / zipper)
pirb_dom_m, pirb_dom_n, pirb_dom_pct = seq_id(hA8[129:198], mA8[129:198])  # aa 130-198 (PirB binding domain)
mut4_m, mut4_n, mut4_pct = seq_id(hA8[138:160], mA8[138:160])  # aa 139-160 (Mut4)
mut5_m, mut5_n, mut5_pct = seq_id(hA8[170:193], mA8[170:193])  # aa 171-193 (Mut5)

ROWS = [
    {
        "scenario_or_feature": "LY3475766 Target Specificity (Free ANGPTL8 vs ANGPTL3/8)",
        "molecular_region": "ANGPTL3/8 complex neo-epitope (ANGPTL3 aa 41-85 + ANGPTL8 aa 39-49/50-76)",
        "species_human": "Binds human ANGPTL3/8 (IC50 = 0.28 nM); NO detectable binding to free ANGPTL8 or ANGPTL3 up to 100 nM (ELISA A560 = 0.072 vs 0.076 ctrl)",
        "species_mouse": "Binds mouse ANGPTL3/8 (IC50 = 1.38 nM); cross-reactive on mouse complex",
        "interference_verdict": "CANNOT block free ANGPTL8 from binding LILRB2 or PirB (no target engagement on free ANGPTL8)",
        "epistemic_tag": "FACT",
        "source": "Balasubramaniam et al., J Lipid Res 2022 (PMC9036128, Table 1 & 2); US Patent 12,180,270 B2",
    },
    {
        "scenario_or_feature": "LY3475766 Epitope on ANGPTL8 (within ANGPTL3/8 complex)",
        "molecular_region": "ANGPTL8 N-terminal proximal CCD (aa 39-49 core HDX protection, 50-76 extended; leucine zipper L35/L38/L45/L49)",
        "species_human": f"Human ANGPTL8 aa 39-49: {hA8[38:49]}",
        "species_mouse": f"Mouse ANGPTL8 aa 39-49: {mA8[38:49]} ({ep_m}/{ep_n} = {ep_pct}% id; aa 32-55 {ep_ext_pct}% id)",
        "interference_verdict": "Competes with LPL & ApoA5 at N-terminal active site; spatially distant from C-terminal PirB/LILRB2 site",
        "epistemic_tag": "FACT",
        "source": "Balasubramaniam et al., J Lipid Res 2022 (PMC9036128, Fig 2-4); Kumari et al., PNAS 2025 (PMC11962473)",
    },
    {
        "scenario_or_feature": "ANGPTL8 Binding Domain for PirB / LILRB2",
        "molecular_region": "ANGPTL8 C-terminal CC-like domain (aa 130-198; specifically Mut4 aa 139-160 and Mut5 aa 171-193)",
        "species_human": f"Human ANGPTL8 aa 130-198 (Mut4: {hA8[138:160]}; Mut5: {hA8[170:193]})",
        "species_mouse": f"Mouse ANGPTL8 aa 130-198: {pirb_dom_m}/{pirb_dom_n} ({pirb_dom_pct}% id); Mut4 {mut4_pct}% id, Mut5 {mut5_pct}% id",
        "interference_verdict": "Truncations A55-198 and A130-198 (lacking N-terminal LY3475766 epitope) still bind PirB -> NO direct epitope overlap",
        "epistemic_tag": "FACT",
        "source": "Li et al., Nat Commun 2023 (PMC10363120, Fig 2j-l & Supp Fig 3b-d)",
    },
    {
        "scenario_or_feature": "ANGPTL3/8 Complex Assembly vs C-terminal Mut5 Region",
        "molecular_region": "ANGPTL8 aa 77-103 & 165-190 (protected in HDX-MS upon ANGPTL3/8 complexation)",
        "species_human": "Overlaps ANGPTL8 Mut5 (aa 171-193) at the ANGPTL3-ANGPTL8 interface",
        "species_mouse": "Conserved complexation interface (3:1 or 2:1 ANGPTL3:ANGPTL8 stoichiometry)",
        "interference_verdict": "Complexation with ANGPTL3 itself partially shields aa 165-190; however, if aa 139-160 (Mut4) remains exposed on ANGPTL3/8, LY3475766 Fab at N-term tip (~20 nm rod) is unlikely to sterically block it",
        "epistemic_tag": "MECH",
        "source": "PMC9036128 Fig 2B & Fig 4; PMC10363120 Fig 2k",
    },
    {
        "scenario_or_feature": "Human LILRB2 vs Mouse PirB (Lilrb3) Receptor Architecture",
        "molecular_region": "Extracellular Ig-like domains (LILRB2 D1-D4 [439 aa ECD] vs PirB D1-D6 [618 aa ECD])",
        "species_human": "LILRB2 (Q8N423, 597 aa): D1(27-110), D2(111-229), D3(230-318), D4(330-419); H*G*Y*C motifs in D1 & D4 bind ANGPTLs",
        "species_mouse": "PirB (P97484, 841 aa): D1-D6; LILRB2 D2~PirB D2 (56%), D3~PirB D5 (57%), D4~PirB D6 (55%); conserved GGQYRCYGAHN motif",
        "interference_verdict": "Both receptors bind ANGPTL8 via its C-terminal aa 130-198 domain; neither human LILRB2 nor mouse PirB is expected to be blocked by LY3475766",
        "epistemic_tag": "MECH",
        "source": "UniProt Q8N423 & P97484; Deng et al., Blood 2014 (PMC4126332); Li et al., Nat Commun 2023 (PMC10363120)",
    },
    {
        "scenario_or_feature": "Note on LDLR Premise in Request",
        "molecular_region": "ANGPTL3/8 LPL/ApoA5 active site vs LDLR pathway",
        "species_human": "LY3475766 blocks ANGPTL3/8-mediated LPL inhibition (not direct ANGPTL3/8-LDLR binding); lowers LDL-C via LDLR-independent remnant clearance",
        "species_mouse": "Lowers TG & non-HDL-C in hypertriglyceridemic mice by derepressing LPL",
        "interference_verdict": "Clarification: primary mechanism is LPL derepression at the ANGPTL3/8 leucine-zipper neo-epitope",
        "epistemic_tag": "FACT",
        "source": "Gaudet et al., Nat Med 2025 (PMC12353791); Vahdat-Lasemi et al., Atherosclerosis 2025",
    },
]

csv_path = os.path.join(OUT_DIR, "ly3475766_epitope_receptor_summary.csv")
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
    w.writeheader()
    w.writerows(ROWS)
print("Wrote:", csv_path)

# Build human vs mouse ANGPTL8 alignment HTML block
aln_lines = []
for i in range(0, len(hA8), 66):
    end = min(i + 66, len(hA8))
    mid = "".join("|" if hA8[j] == mA8[j] else "." for j in range(i, end))
    aln_lines.append(f"{i+1:3d}  {hA8[i:end]}  {end}  (Human)")
    aln_lines.append(f"     {mid}")
    aln_lines.append(f"{i+1:3d}  {mA8[i:end]}  {end}  (Mouse)\n")
aln_text = "\n".join(aln_lines)

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>mAb LY3475766 vs ANGPTL8-LILRB2 (Human) &amp; PirB (Mouse) — RIC-425</title>
<style>
  :root {{
    --nn-navy: #001965;
    --nn-teal: #00857C;
    --nn-red: #D9383A;
    --bg: #f7f9fc;
    --card: #ffffff;
    --border: #dce3ee;
    --text: #1c2434;
  }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 28px; line-height: 1.55; }}
  .container {{ max-width: 1140px; margin: 0 auto; }}
  .header {{ background: var(--nn-navy); color: #fff; padding: 24px 28px; border-radius: 10px; margin-bottom: 20px; }}
  .header h1 {{ margin: 0 0 6px 0; font-size: 21px; }}
  .header .meta {{ font-size: 13px; color: #cfd9ec; }}
  .verdict-box {{ background: #fdf2f2; border-left: 5px solid var(--nn-red); padding: 16px 20px; border-radius: 6px; margin-bottom: 20px; }}
  .verdict-box h2 {{ margin: 0 0 8px 0; font-size: 16px; color: var(--nn-red); }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 20px; margin-bottom: 20px; }}
  .card h2 {{ margin-top: 0; font-size: 17px; color: var(--nn-navy); border-bottom: 2px solid var(--bg); padding-bottom: 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }}
  th, td {{ border: 1px solid var(--border); padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #eef2f8; color: var(--nn-navy); font-weight: 600; }}
  .tag {{ display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 600; }}
  .tag-fact {{ background: #e0f2fe; color: #0369a1; }}
  .tag-mech {{ background: #ede9fe; color: #5b21b6; }}
  .tag-hyp {{ background: #fee2e2; color: #991b1b; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 6px; overflow-x: auto; font-size: 12px; line-height: 1.4; }}
  code {{ background: #eef2f8; padding: 2px 5px; border-radius: 3px; font-size: 12px; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>mAb LY3475766 — Analysis of Potential Interference with ANGPTL8 Binding to Human LILRB2 &amp; Mouse PirB</h1>
    <div class="meta">Jira: RIC-425 | Requester: ZHCO (Zheng Cao) | Analyst: QYJI | Date: 2026-12-03</div>
  </div>

  <div class="verdict-box">
    <h2>Executive Verdict: NO — LY3475766 is NOT expected to prevent ANGPTL8 from binding human LILRB2 or mouse PirB</h2>
    <ul>
      <li><strong>1. Free / Monomeric ANGPTL8 (FACT):</strong> LY3475766 is <em>not</em> a two-arm bispecific antibody; it is a <strong>complex-specific mAb</strong> raised against the ANGPTL3/8 complex and counter-screened to eliminate antibodies binding free ANGPTL3 or free ANGPTL8. In ELISA (<code>PMC9036128</code>, Table 1), LY3475766 shows <strong>no detectable binding to free ANGPTL8</strong> up to 100 nM. Therefore, it <strong>cannot</strong> block free ANGPTL8 from engaging human LILRB2 or mouse PirB.</li>
      <li><strong>2. ANGPTL8 within the ANGPTL3/8 Complex (FACT + MECH):</strong> Even on the intact ANGPTL3/8 complex, LY3475766 binds an <strong>N-terminal conformational neo-epitope</strong> (ANGPTL8 residues <strong>39&ndash;49</strong> / 50&ndash;76 + ANGPTL3 residues 41&ndash;85) at the LPL/ApoA5 active site. In contrast, ANGPTL8 binds PirB/LILRB2 via its <strong>C-terminal CC-like domain</strong> (residues <strong>130&ndash;198</strong>; specifically Mut4 <strong>139&ndash;160</strong> and Mut5 <strong>171&ndash;193</strong>, <code>PMC10363120</code>). Truncated ANGPTL8 constructs lacking the N-terminal LY3475766 epitope (<code>A55&ndash;198</code>, <code>A130&ndash;198</code>) still bind PirB, demonstrating <strong>non-overlapping binding sites</strong> spatially separated along the ~20 nm coiled-coil rod.</li>
      <li><strong>3. Mechanism Clarification (FACT):</strong> LY3475766 neutralizes ANGPTL3/8 inhibition of <strong>lipoprotein lipase (LPL)</strong> (and competes with ApoA5) rather than directly blocking an ANGPTL3/8&ndash;LDLR interaction; its LDL-C lowering is LDLR-independent.</li>
    </ul>
  </div>

  <div class="card">
    <h2>1. Domain Architecture &amp; Non-Overlapping Binding Sites on ANGPTL8 (198 aa)</h2>
    <svg width="100%" viewBox="0 0 960 175" xmlns="http://www.w3.org/2000/svg" style="background:#fafbfd;border:1px solid #e2e8f0;border-radius:6px;">
      <!-- Main ANGPTL8 bar -->
      <rect x="40" y="65" width="880" height="28" rx="4" fill="#e2e8f0" stroke="#64748b"/>
      <!-- Signal peptide 1-21 -->
      <rect x="40" y="65" width="93" height="28" rx="3" fill="#475569"/>
      <text x="86" y="83" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SP (1-21)</text>
      <!-- LY3475766 epitope 39-76 (core 39-49) -->
      <rect x="210" y="65" width="168" height="28" fill="#00857C"/>
      <text x="294" y="83" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">LY3475766 / LPL (39-76)</text>
      <!-- Complexation 77-103 -->
      <rect x="378" y="65" width="118" height="28" fill="#94a3b8"/>
      <text x="437" y="83" fill="#fff" font-size="11" text-anchor="middle">A3/8 (77-103)</text>
      <!-- PirB / LILRB2 Mut4 139-160 -->
      <rect x="654" y="65" width="98" height="28" fill="#D9383A"/>
      <text x="703" y="83" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">Mut4 (139-160)</text>
      <!-- PirB / LILRB2 Mut5 171-193 -->
      <rect x="796" y="65" width="102" height="28" fill="#b91c1c"/>
      <text x="847" y="83" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">Mut5 (171-193)</text>
      <!-- Brackets above -->
      <line x1="210" y1="45" x2="378" y2="45" stroke="#00857C" stroke-width="2"/>
      <text x="294" y="36" fill="#00857C" font-size="12" text-anchor="middle" font-weight="700">LY3475766 Neo-Epitope (N-term CCD; only in ANGPTL3/8)</text>
      <line x1="614" y1="115" x2="920" y2="115" stroke="#D9383A" stroke-width="2"/>
      <text x="767" y="135" fill="#D9383A" font-size="12" text-anchor="middle" font-weight="700">PirB / LILRB2 Binding Domain (A130-198; C-term CC-like)</text>
      <text x="767" y="153" fill="#5a667a" font-size="11" text-anchor="middle">(Note: aa 165-190 also shows HDX protection upon ANGPTL3/8 complexation)</text>
    </svg>
  </div>

  <div class="card">
    <h2>2. Evidence &amp; Species Comparison Matrix (Human LILRB2 vs Mouse PirB)</h2>
    <table>
      <tr>
        <th>Dimension</th>
        <th>Human (ANGPTL8 / LILRB2)</th>
        <th>Mouse (Angptl8 / PirB)</th>
        <th>Tag</th>
      </tr>
      <tr>
        <td><strong>LY3475766 Binding &amp; Potency</strong></td>
        <td>Binds ANGPTL3/8 complex (IC<sub>50</sub> = 0.28 nM); <strong>zero binding</strong> to free ANGPTL8 up to 100 nM.</td>
        <td>Binds mouse ANGPTL3/8 complex (IC<sub>50</sub> = 1.38 nM); cross-reactive in vivo TG lowering.</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>ANGPTL8 Epitope Conservation (aa 39&ndash;49)</strong></td>
        <td><code>{hA8[38:49]}</code> (core HDX-MS protected peptide in ANGPTL3/8)</td>
        <td><code>{mA8[38:49]}</code> (<strong>{ep_m}/{ep_n} = {ep_pct}%</strong> identity; aa 32&ndash;55 = {ep_ext_pct}% id)</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>PirB / LILRB2 Binding Site on ANGPTL8 (aa 130&ndash;198)</strong></td>
        <td>Mut4 (139&ndash;160): <code>{hA8[138:160]}</code><br>Mut5 (171&ndash;193): <code>{hA8[170:193]}</code></td>
        <td>aa 130&ndash;198: <strong>{pirb_dom_m}/{pirb_dom_n} ({pirb_dom_pct}%</strong> id)<br>Mut4: {mut4_pct}% id; Mut5: {mut5_pct}% id</td>
        <td><span class="tag tag-fact">FACT</span></td>
      </tr>
      <tr>
        <td><strong>Receptor Domain Architecture</strong></td>
        <td><strong>LILRB2 (Q8N423, 597 aa):</strong> 4 Ig-like ECDs (D1&ndash;D4). H*G*Y*C motifs in D1/D4 mediate ANGPTL binding.</td>
        <td><strong>PirB / Lilrb3 (P97484, 841 aa):</strong> 6 Ig-like ECDs (D1&ndash;D6). LILRB2 D2&ndash;D4 align to PirB D2/D5/D6 (55&ndash;57% id).</td>
        <td><span class="tag tag-mech">MECH</span></td>
      </tr>
      <tr>
        <td><strong>Predicted LY3475766 Effect on ANGPTL8&ndash;Receptor Binding</strong></td>
        <td><strong>No blockade</strong> of free ANGPTL8&ndash;LILRB2; <strong>unlikely steric blockade</strong> on ANGPTL3/8 complex (N-term vs C-term separation).</td>
        <td><strong>No blockade</strong> of free Angptl8&ndash;PirB; <strong>unlikely steric blockade</strong> on mouse Angptl3/8 complex.</td>
        <td><span class="tag tag-mech">MECH</span></td>
      </tr>
    </table>
  </div>

  <div class="card">
    <h2>3. Human vs Mouse ANGPTL8 Sequence Alignment ({full_m}/{full_n} = {full_pct}% Identity)</h2>
    <pre>{aln_text}</pre>
  </div>

  <div class="card">
    <h2>4. Boltz-2 Structural Modeling (Marjorie GPU, Jobs 14904507 &amp; 14909410)</h2>
    <p>We ran both full-length complexes (Job <code>14904507</code>) and domain-focused 5-sample predictions (Job <code>14909410</code>, NVIDIA L4, <code>recycling_steps=3</code>, <code>diffusion_samples=5</code>):</p>
    <table>
      <tr><th>Complex (Model 0)</th><th>Confidence / ipTM</th><th>Predicted Interface Contacts (&lt;4.5 &Aring;)</th><th>Interpretation &amp; Alignment with Experiment</th></tr>
      <tr>
        <td><code>a3_8_nterm_fab</code><br>(2:1 ANGPTL3<sub>17-105</sub>:ANGPTL8<sub>22-85</sub> + LY3475766 Fab)</td>
        <td><strong>conf = 0.852<br>ipTM = 0.908</strong></td>
        <td>LY3475766 VH contacts ANGPTL3 aa 77&ndash;94 (adjacent to ANGPTL8 N-term at 7.98 &Aring;) within the N-terminal coiled-coil active site.</td>
        <td><span class="tag tag-mech">MECH</span> High-confidence pose (ipTM 0.908) places LY3475766 at the N-terminal ANGPTL3/8 LPL-inhibitory bundle, remote from C-terminal aa 130&ndash;198.</td>
      </tr>
      <tr>
        <td><code>a8_cterm_pirb_d1d2</code><br>(Mouse ANGPTL8<sub>130-198</sub> + PirB D1&ndash;D2<sub>25-220</sub>)</td>
        <td><strong>conf = 0.774<br>ipTM = 0.646</strong></td>
        <td>mANGPTL8 aa 142&ndash;160 (<strong>Mut4</strong>) &amp; 171&ndash;189 (<strong>Mut5</strong>) &harr; PirB D1 aa 57&ndash;65 &amp; <strong>95&ndash;97</strong> (<code>QYRC</code> motif).</td>
        <td><span class="tag tag-mech">MECH</span> Converged pose (ipTM 0.646) independently recovers both Mut4/Mut5 on ANGPTL8 and the conserved D1 <code>QYRC</code> binding motif on PirB.</td>
      </tr>
      <tr>
        <td><code>a8_cterm_lilrb2_d1d2</code><br>(Human ANGPTL8<sub>130-198</sub> + LILRB2 D1&ndash;D2<sub>22-229</sub>)</td>
        <td>conf = 0.703<br>ipTM = 0.340</td>
        <td>hANGPTL8 aa 153&ndash;160 (<strong>Mut4</strong>) &amp; 171&ndash;186 (<strong>Mut5</strong>) &harr; LILRB2 D1 aa 59&ndash;65 &amp; <strong>95&ndash;97</strong>.</td>
        <td><span class="tag tag-hyp">HYP</span> Mirrors the exact PirB D1 &harr; Mut4/Mut5 geometry, though human complex ipTM (0.340) is moderate-low.</td>
      </tr>
    </table>
    <p><strong>Modeling takeaway:</strong> Focused Boltz-2 predictions cleanly separate the two functional ends of ANGPTL8: LY3475766 engages the N-terminal ANGPTL3/8 active site (<code>ipTM = 0.908</code>), whereas PirB/LILRB2 D1 engages the C-terminal Mut4/Mut5 CC-like domain (<code>ipTM = 0.646</code> for mouse PirB). Together with ELISA showing zero binding of LY3475766 to free ANGPTL8, both experimental and structural modeling evidence support <strong>no blockade</strong> of ANGPTL8&ndash;LILRB2 or ANGPTL8&ndash;PirB by LY3475766.</p>
  </div>
</div>
</body>
</html>
"""

html_path = os.path.join(OUT_DIR, "ly3475766_lilrb2_pirb_analysis_report.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
print("Wrote:", html_path)
