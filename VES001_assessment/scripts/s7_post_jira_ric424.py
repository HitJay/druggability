"""Post Round-2 structure-based similarity & off-target fishing summary comment to RIC-424."""
import json
import os
import subprocess

TOK = open(os.path.expanduser("~/.config/jira/token")).read().strip()
ISSUE = "RIC-424"

BODY = r"""h3. Round 2 — Structure-Based Similarity & Off-Target Fishing Screen (2026-12-04)

Following ZHCO's follow-up providing commercial catalog links (MedChemExpress / TargetMol: SORT1-IN-5), we verified the chemical identity against the published VES-001 data and executed a 2D similarity/substructure closure plus validation-gated 3D Vina docking screen.

h4. 1. Structure Identity Verification [FACT]
* *Compound:* SORT1-IN-5 (CAS 3031580-91-0; WO2024047227A1 Example 3; Vesper Bio ApS).
* *Canonical freebase SMILES:* {{CC(C)(C)CC[C@H](NCc1ccc2c(c1)COCC2)C(=O)O}} (C18H27NO3, MW 305.42, (2S) zwitterion at pH 7.4, InChIKey {{URPXDTIEIRWSCK-INIZCTEOSA-N}}; mesylate salt InChIKey {{VUGMMENCKLCERU-NTISSMGPSA-N}}).
* *Cross-verification vs Klem et al. Nat Commun 2026 (PMC13669324):* Exact match on mesylate salt form, rat oral dosing formulation (20% SBE-beta-CD in water, 20 mg/mL, 100 mg/kg PO, 5 mL/kg), and MetaQuant microdialysis probe in vitro recovery (*69.8 +/- 3.40%*, identical to two decimal places).

h4. 2. Key Findings & Audited False Positives [FACT / OBS]
* *Overall verdict:* No credible direct off-target protein binder identified.
* *2D chemical space:* 0 ChEMBL compounds >= 0.50 ECFP4 Tc (max 0.415, CHEMBL5010823, no protein activity). PubChem exact CIDs 170973944 / 176007379 have 0 BioAssays; closest PubChem active neighbors (Tc 0.35-0.66) are all Vesper Bio's own SORT1 patent series (US20250268854-A1). Top ChEMBL substructure hits are Sortilin/Progranulin (CHEMBL4741088 Tc=0.373 IC50=170 nM; CHEMBL4751566 Tc=0.349 IC50=90 nM; CHEMBL4752312 Tc=0.314 IC50=20 nM); 0 off-target protein records across top-25 ChEMBL SORT1 analogs.
* *Three public database/catalog false positives audited & excluded:*
** *KHK (P50053, PubChem AID 2202295):* CID 167496405 (chroman-6-yl isomer, Tc=0.661) is mislinked during BindingDB patent ingestion to Gilead's unrelated spiro-benzofuran-imidazolidinedione KHK patent (US12410160-B2).
** *NTS (P30990, PubChem AID 2202264):* Assay protocol confirms [3H]-neurotensin displacement on h-SORT1; NTS is the displaced radioligand, not an off-target.
** *EGFR (P00533):* Uncited TargetMol T201789 datasheet auto-tag; zero chemical/experimental support.

h4. 3. Validation-Gated 3D Vina Docking Summary (pH 7.4 zwitterion, 3 replicates, exhaustiveness=16)
|| Target (PDB) || Role || Redock Gate || Native (kcal/mol) || VES-001 (kcal/mol) || dScore || Notes ||
| SORT1 (4N7E) | Positive control (NTIS1) | PASS (0.12 A) | -9.11 | -7.96 +/- 0.06 | +1.15 | Carboxylate salt bridge to ARG292:NH2 (3.09 A) |
| KHK (6W0Z) | DB misannotation audit | PASS (0.09 A) | -9.51 | -7.79 +/- 0.05 | +1.72 | Displaced 4.01 A from catalytic core (Artifact) |
| PRMT5 (4X61+SAM) | ChEMBL fragment (Tc 0.34) | PASS (0.20 A) | -10.67 | -8.60 +/- 0.02 | +2.07 | Tier 4 exploratory only |
| MGLL (5ZUN) | ChEMBL fragment (Tc 0.27) | PASS (0.14 A) | -13.40 | -9.67 +/- 0.04 | +3.73 | Tier 4 exploratory only |
| PIR (5JCT+Fe) | ChEMBL fragment (Tc 0.30) | PASS (1.09 A) | -12.63 | -8.55 +/- 0.04 | +4.08 | Tier 4 exploratory only |
| PYGL / KLKB1 / EGFR | Fragment / catalog noise | FAIL (3.31-5.03 A) | - | - | - | Unvalidated gate (skipped / Artifact) |

*ADME/DDI note (T4/HYP):* Low-Tc carboxylic-acid neighbors (Tc 0.237) flag renal organic anion transporters (OAT1/OAT3/MRP2) as a routine DDI watch item (not CNS off-target pharmacology).

h4. 4. Deliverables & Verification
* Unit tests: {{pytest VES001_assessment/tests/}} — 6/6 passed.
* Shared drive deliverables (CIFS + Windows R: drive, sha256 verified):
{noformat}
CIFS:    /TDE_TV/shared_folder/QYJI/druggability/RIC-424_VES001/
Windows: R:\DT\TDE_TV\shared_folder\QYJI\druggability\RIC-424_VES001\
  - ves001_structure_offtarget_report.html
  - ves001_structure_offtarget_candidates.csv
  - email_draft_to_ZHCO_VES001_round2.txt
Local scripts: /das/user/QYJI/druggability/VES001_assessment/scripts/ (s1b..s6)
{noformat}
"""

payload_path = "/home/QYJI/.hermes/cache/scratch/ric424_comment.json"
with open(payload_path, "w") as f:
    json.dump({"body": BODY}, f)

r = subprocess.run(
    [
        "curl", "-sS", "-X", "POST",
        "-H", f"Authorization: Bearer {TOK}",
        "-H", "Content-Type: application/json",
        "-d", f"@{payload_path}",
        f"https://jira.novonordisk.com/rest/api/2/issue/{ISSUE}/comment",
    ],
    capture_output=True, text=True, check=True,
)
resp = json.loads(r.stdout)
cid = resp.get("id")
assert cid, f"Failed to post comment: {r.stdout[:400]}"
print(f"Posted comment id={cid} to {ISSUE} (len={len(resp.get('body', ''))})")
