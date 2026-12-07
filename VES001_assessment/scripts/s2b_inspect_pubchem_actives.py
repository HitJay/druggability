"""Inspect PubChem >=80% active neighbors and CHEMBL5010823 from s2_similarity_closure.json."""
import json

with open("/das/user/QYJI/druggability/VES001_assessment/data/s2_similarity_closure.json") as f:
    d = json.load(f)

print("=== PubChem >=80% active neighbors sorted by ECFP4 Tc ===")
pcs = sorted(d["pubchem_80_active_neighbors"], key=lambda x: -(x["rdkit_ecfp4_tanimoto"] or 0))
for r in pcs:
    print(f"CID {r['cid']} | Tc={r['rdkit_ecfp4_tanimoto']} | {r['smiles']}")
    for a in r["active_assays"]:
        gi = a.get("gene_info", {})
        sym = gi.get("symbol", "")
        org = gi.get("organism", "")
        print(f"    AID {a['aid']} | val={a['activity_uM']} uM | gene={sym} ({org}) | acc={a['protein_acc']} | tgt={a['target_name']} | assay={a['assay_name'][:100]}")
