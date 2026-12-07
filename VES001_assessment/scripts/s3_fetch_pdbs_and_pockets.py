"""Step 3: Verify PDB entries and co-crystal ligand codes via RCSB/PDBe API,
then download clean PDB files for the Vina validation-gate docking panel.
"""
import json
import os
import requests

PDB_DIR = "/das/user/QYJI/druggability/VES001_assessment/data/pdbs"
os.makedirs(PDB_DIR, exist_ok=True)
OUT_JSON = "/das/user/QYJI/druggability/VES001_assessment/data/s3_pdb_panel.json"

# Curated candidate PDBs: (gene, role, pdb_id, preferred_ligand_code_or_None)
CANDIDATES = [
    ("SORT1", "Positive Control (Anchor, NTIS1 pocket)", "4N7E", "2JQ"),
    ("PYGL", "ChEMBL substruct neighbor (Tc=0.307, IC50 25 nM)", "2ATI", None),
    ("PRMT5", "ChEMBL isochroman neighbor (Tc=0.342, IC50 230 nM)", "4X61", "3XV"),
    ("PIR", "ChEMBL isochroman neighbor (Tc=0.299, Kd 27 nM)", "5JCT", "6JQ"),
    ("MGLL", "ChEMBL isochroman neighbor (Tc=0.271, pChEMBL 7.11)", "5ZUN", "9JX"),
    ("KLKB1", "ChEMBL isochroman neighbor (Tc=0.295, pChEMBL 6.26)", "5TJX", "GBT"),
    ("KHK", "PubChem/BindingDB misannotation audit (AID 2202295)", "6W0Z", "S6D"),
    ("NTSR1", "Catalog class control (SafetyScreen87 negative)", "4XEE", None),
    ("EGFR", "TargetMol catalog noise audit", "4HJO", None),
]

IGNORE_LIGS = {
    "HOH", "SO4", "PO4", "GOL", "EDO", "PEG", "PGE", "DMS", "ACT", "CL", "NA",
    "MG", "ZN", "CA", "K", "MN", "FE", "FE2", "NAG", "BMA", "MAN", "FUC", "NDG",
    "TRS", "MES", "HEPES", "EPE", "CIT", "FMT", "MPD", "BME", "DTT", "IMD",
    "OLC", "CLR", "CHS", "BOG", "LMG", "DMU", "PLM", "STE", "MYR", "ACE", "NME",
    "SO3", "NO3", "IOD", "BR", "NI", "CO", "CU", "CD", "HG", "UNX", "UNL",
}

SESSION = requests.Session()


def inspect_and_download(gene, role, pdb_id):
    pdb_l = pdb_id.lower()
    rcsb = SESSION.get(f"https://data.rcsb.org/rest/v1/core/entry/{pdb_id}", timeout=20).json()
    title = (rcsb.get("struct") or {}).get("title", "")
    res_list = (rcsb.get("rcsb_entry_info") or {}).get("resolution_combined", [])
    res = res_list[0] if res_list else None

    pdbe = SESSION.get(f"https://www.ebi.ac.uk/pdbe/api/pdb/entry/ligand_monomers/{pdb_l}", timeout=20).json()
    ligs = pdbe.get(pdb_l, []) if isinstance(pdbe, dict) else []

    # Filter drug-like ligands
    drug_ligs = []
    seen = set()
    for l in ligs:
        cc = l.get("chem_comp_id")
        ch = l.get("chain_id")
        resno = l.get("author_residue_number")
        name = l.get("chem_comp_name", "")
        if cc and cc not in IGNORE_LIGS:
            key = (cc, ch, resno)
            if key not in seen:
                seen.add(key)
                drug_ligs.append({"chem_comp_id": cc, "chain_id": ch, "resno": resno, "name": name})

    pdb_path = os.path.join(PDB_DIR, f"{pdb_id}.pdb")
    if not os.path.exists(pdb_path):
        r = SESSION.get(f"https://files.rcsb.org/download/{pdb_id}.pdb", timeout=30)
        r.raise_for_status()
        with open(pdb_path, "w") as f:
            f.write(r.text)

    return {
        "gene": gene,
        "role": role,
        "pdb_id": pdb_id,
        "resolution": res,
        "title": title,
        "pdb_path": pdb_path,
        "ligands": drug_ligs,
    }


def main():
    panel = []
    for gene, role, pdb_id, _ in CANDIDATES:
        info = inspect_and_download(gene, role, pdb_id)
        panel.append(info)
        lig_summary = [(x["chem_comp_id"], x["chain_id"], x["resno"], x["name"][:40]) for x in info["ligands"][:5]]
        print(f"{gene:6s} | {pdb_id} ({info['resolution']} A) | ligs={lig_summary}")
    with open(OUT_JSON, "w") as f:
        json.dump(panel, f, indent=2)
    print(f"\nSaved -> {OUT_JSON}")


if __name__ == "__main__":
    main()
