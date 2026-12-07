"""Step 2: Resolve PubChem 80%-similar active neighbors, ChEMBL top neighbors
(including CHEMBL5010823, CHEMBL4741088, etc.), and ChEMBL SORT1 (CHEMBL3091 /
CHEMBL4680051) chemical space + off-targets. Fast, bounded HTTP calls.
"""
import json
import os
import time
from collections import defaultdict

import requests
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdMolDescriptors, rdFingerprintGenerator

MORGAN_GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
DATA_DIR = "/das/user/QYJI/druggability/VES001_assessment/data"
os.makedirs(DATA_DIR, exist_ok=True)
OUT_JSON = os.path.join(DATA_DIR, "s2_similarity_closure.json")

FB_SMILES = "CC(C)(C)CC[C@H](NCc1ccc2c(c1)COCC2)C(=O)O"
FB_MOL = Chem.MolFromSmiles(FB_SMILES)
Q_FP = MORGAN_GEN.GetFingerprint(FB_MOL)

CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Hermes-Druggability-VES001/1.0"})


def get_json(url, timeout=25, retries=2):
    for attempt in range(retries):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 404:
                return None
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 * (attempt + 1))
                continue
            return None
        except Exception:
            if attempt == retries - 1:
                return None
            time.sleep(2)
    return None


def tc_to_ves001(smi):
    if not smi:
        return None
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    return round(DataStructs.TanimotoSimilarity(Q_FP, MORGAN_GEN.GetFingerprint(m)), 4)


def resolve_pubchem_neighbors():
    print("=== A. Resolving PubChem 80% similar active neighbors ===", flush=True)
    import urllib.parse
    q_smi = urllib.parse.quote(FB_SMILES, safe="")
    d = get_json(f"{PUBCHEM_BASE}/compound/fastsimilarity_2d/smiles/{q_smi}/cids/JSON?Threshold=80&MaxRecords=200", timeout=40)
    cids_80 = [c for c in (d.get("IdentifierList", {}).get("CID", []) if isinstance(d, dict) else []) if c not in (0, 170973944, 176007379)]
    print(f"  Total PubChem >=80% CIDs: {len(cids_80)}", flush=True)

    active_cids = []
    for i in range(0, len(cids_80), 80):
        batch = cids_80[i:i+80]
        aids_d = get_json(f"{PUBCHEM_BASE}/compound/cid/{','.join(map(str, batch))}/aids/JSON?aids_type=active", timeout=40)
        if isinstance(aids_d, dict) and "InformationList" in aids_d:
            for info in aids_d["InformationList"].get("Information", []):
                if info.get("AID"):
                    active_cids.append((info["CID"], info["AID"]))
    print(f"  Active PubChem >=80% CIDs: {len(active_cids)}", flush=True)

    if not active_cids:
        return []

    cid_list = [c for c, _ in active_cids]
    props = get_json(f"{PUBCHEM_BASE}/compound/cid/{','.join(map(str, cid_list))}/property/ConnectivitySMILES,InChIKey,IUPACName/JSON")
    prop_map = {}
    if isinstance(props, dict) and "PropertyTable" in props:
        for p in props["PropertyTable"].get("Properties", []):
            prop_map[p["CID"]] = p

    records = []
    gene_ids = set()
    for cid, aids in active_cids:
        p = prop_map.get(cid, {})
        smi = p.get("ConnectivitySMILES") or p.get("SMILES") or ""
        tc = tc_to_ves001(smi)
        asum = get_json(f"{PUBCHEM_BASE}/compound/cid/{cid}/assaysummary/JSON", timeout=25)
        active_rows = []
        if isinstance(asum, dict) and "Table" in asum:
            cols = asum["Table"].get("Columns", {}).get("Column", [])
            for row in asum["Table"].get("Row", []):
                cells = row.get("Cell", [])
                if len(cells) >= 8 and cells[4] == "Active":
                    gid = str(cells[6]).strip() if cells[6] else ""
                    if gid.isdigit():
                        gene_ids.add(gid)
                    active_rows.append({
                        "aid": cells[0],
                        "outcome": cells[4],
                        "protein_acc": cells[5],
                        "gene_id": gid,
                        "activity_uM": cells[7],
                        "assay_name": cells[8] if len(cells) > 8 else "",
                        "target_name": cells[10] if len(cells) > 10 else "",
                    })
        records.append({
            "cid": cid,
            "smiles": smi,
            "inchikey": p.get("InChIKey"),
            "iupac": p.get("IUPACName"),
            "rdkit_ecfp4_tanimoto": tc,
            "active_assays": active_rows,
        })
        print(f"    CID {cid} | Tc={tc} | active_rows={len(active_rows)}", flush=True)
        time.sleep(0.15)

    # Resolve GeneIDs via NCBI esummary
    gene_map = {}
    if gene_ids:
        g = get_json(f"{NCBI_BASE}/esummary.fcgi?db=gene&id={','.join(sorted(gene_ids))}&retmode=json")
        if isinstance(g, dict) and "result" in g:
            for gid in gene_ids:
                info = g["result"].get(gid)
                if isinstance(info, dict):
                    gene_map[gid] = {
                        "symbol": info.get("nomenclaturesymbol") or info.get("name"),
                        "description": info.get("description"),
                        "organism": (info.get("organism") or {}).get("scientificname"),
                    }
    for r in records:
        for a in r["active_assays"]:
            if a["gene_id"] in gene_map:
                a["gene_info"] = gene_map[a["gene_id"]]
    return records


def resolve_chembl_top_neighbors():
    print("=== B. Resolving ChEMBL top similarity & substructure neighbors ===", flush=True)
    import urllib.parse
    q_smi = urllib.parse.quote(FB_SMILES, safe="")
    neighbors = {}

    d = get_json(f"{CHEMBL_BASE}/similarity/{q_smi}/40.json?limit=200", timeout=40)
    for m in (d.get("molecules", []) if isinstance(d, dict) else []):
        mid = m.get("molecule_chembl_id")
        ms = (m.get("molecule_structures") or {}).get("canonical_smiles")
        if mid:
            neighbors[mid] = {"molecule_chembl_id": mid, "source": "sim_40", "smiles": ms, "tc": tc_to_ves001(ms), "pref_name": m.get("pref_name")}

    for label, ss in [
        ("dimethylhexanoic_aa", "CC(C)(C)CCC(N)C(=O)O"),
        ("isochroman_methylamine", "NCc1ccc2c(c1)COCC2"),
    ]:
        d = get_json(f"{CHEMBL_BASE}/substructure/{urllib.parse.quote(ss, safe='')}.json?limit=100", timeout=40)
        for m in (d.get("molecules", []) if isinstance(d, dict) else []):
            mid = m.get("molecule_chembl_id")
            ms = (m.get("molecule_structures") or {}).get("canonical_smiles")
            if mid and mid not in neighbors:
                neighbors[mid] = {"molecule_chembl_id": mid, "source": f"sub_{label}", "smiles": ms, "tc": tc_to_ves001(ms), "pref_name": m.get("pref_name")}

    ranked = sorted(neighbors.values(), key=lambda x: (x["tc"] or 0), reverse=True)
    top30 = ranked[:30]
    m_map = {m["molecule_chembl_id"]: m for m in top30}

    acts = []
    for i in range(0, len(top30), 15):
        batch = [m["molecule_chembl_id"] for m in top30[i:i+15]]
        d = get_json(f"{CHEMBL_BASE}/activity.json?molecule_chembl_id__in={','.join(batch)}&limit=500", timeout=35)
        if isinstance(d, dict):
            acts.extend(d.get("activities", []))

    tids = sorted({a.get("target_chembl_id") for a in acts if a.get("target_chembl_id")})
    tcache = {}
    for i in range(0, len(tids), 30):
        d = get_json(f"{CHEMBL_BASE}/target.json?target_chembl_id__in={','.join(tids[i:i+30])}&limit=100", timeout=30)
        if isinstance(d, dict):
            for td in d.get("targets", []):
                tcache[td["target_chembl_id"]] = {
                    "pref_name": td.get("pref_name"),
                    "target_type": td.get("target_type"),
                    "organism": td.get("organism"),
                    "uniprot": [c.get("accession") for c in td.get("target_components", []) if c.get("accession")],
                }

    rows = []
    for a in acts:
        mid = a.get("molecule_chembl_id")
        tid = a.get("target_chembl_id")
        tm = tcache.get(tid, {})
        if tm.get("target_type") not in ("SINGLE PROTEIN", "PROTEIN COMPLEX", "PROTEIN FAMILY", "PROTEIN-PROTEIN INTERACTION"):
            continue
        rows.append({
            "molecule_chembl_id": mid,
            "source": m_map[mid]["source"],
            "tc": m_map[mid]["tc"],
            "smiles": m_map[mid]["smiles"],
            "target_chembl_id": tid,
            "target_pref_name": tm.get("pref_name"),
            "organism": tm.get("organism"),
            "uniprot": tm.get("uniprot", []),
            "standard_type": a.get("standard_type"),
            "standard_relation": a.get("standard_relation"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "pchembl_value": a.get("pchembl_value"),
        })

    print(f"  Top-30 neighbors -> {len(rows)} protein activity rows", flush=True)
    for r in sorted(rows, key=lambda x: -(x["tc"] or 0))[:25]:
        print(f"    {r['molecule_chembl_id']} (Tc={r['tc']}) -> {r['target_pref_name']} ({r['organism']}) {r['standard_type']} {r['standard_relation']} {r['standard_value']} {r['standard_units']} pChEMBL={r['pchembl_value']}", flush=True)
    return top30, rows


def resolve_sort1_space():
    print("=== C. Resolving ChEMBL SORT1 (CHEMBL3091 & CHEMBL4680051) space ===", flush=True)
    sort1_acts = []
    for tid in ["CHEMBL3091", "CHEMBL4680051"]:
        d = get_json(f"{CHEMBL_BASE}/activity.json?target_chembl_id={tid}&limit=500", timeout=35)
        if isinstance(d, dict):
            tot = d.get("page_meta", {}).get("total_count", 0)
            a_list = d.get("activities", [])
            sort1_acts.extend(a_list)
            print(f"  {tid}: fetched {len(a_list)} / total {tot}", flush=True)
            if tot > 500:
                d2 = get_json(f"{CHEMBL_BASE}/activity.json?target_chembl_id={tid}&limit=500&offset=500", timeout=35)
                if isinstance(d2, dict):
                    sort1_acts.extend(d2.get("activities", []))

    by_mol = {}
    for a in sort1_acts:
        mid = a.get("molecule_chembl_id")
        smi = a.get("canonical_smiles")
        if not mid or not smi:
            continue
        if mid not in by_mol:
            by_mol[mid] = {
                "molecule_chembl_id": mid,
                "smiles": smi,
                "tc": tc_to_ves001(smi),
                "best_pchembl": None,
                "best_val": None,
                "n_records": 0,
            }
        by_mol[mid]["n_records"] += 1
        pv = a.get("pchembl_value")
        if pv is not None:
            pv = float(pv)
            if by_mol[mid]["best_pchembl"] is None or pv > by_mol[mid]["best_pchembl"]:
                by_mol[mid]["best_pchembl"] = pv
                by_mol[mid]["best_val"] = f"{a.get('standard_type')} {a.get('standard_relation')} {a.get('standard_value')} {a.get('standard_units')}"

    ranked = sorted(by_mol.values(), key=lambda x: (x["tc"] or 0), reverse=True)
    print(f"  Unique ChEMBL SORT1 ligands: {len(ranked)}", flush=True)
    for m in ranked[:15]:
        print(f"    {m['molecule_chembl_id']} | Tc={m['tc']} | pChEMBL={m['best_pchembl']} ({m['best_val']}) | {m['smiles']}", flush=True)

    # Off-targets of top 25 closest SORT1 ligands
    top25 = ranked[:25]
    t25_map = {m["molecule_chembl_id"]: m for m in top25}
    ot_raw = []
    for i in range(0, len(top25), 15):
        batch = [m["molecule_chembl_id"] for m in top25[i:i+15]]
        d = get_json(f"{CHEMBL_BASE}/activity.json?molecule_chembl_id__in={','.join(batch)}&limit=500", timeout=35)
        if isinstance(d, dict):
            ot_raw.extend(d.get("activities", []))

    ot_tids = sorted({a.get("target_chembl_id") for a in ot_raw if a.get("target_chembl_id") not in ("CHEMBL3091", "CHEMBL4680051", None)})
    tcache = {}
    for i in range(0, len(ot_tids), 30):
        d = get_json(f"{CHEMBL_BASE}/target.json?target_chembl_id__in={','.join(ot_tids[i:i+30])}&limit=100", timeout=30)
        if isinstance(d, dict):
            for td in d.get("targets", []):
                tcache[td["target_chembl_id"]] = {
                    "pref_name": td.get("pref_name"),
                    "target_type": td.get("target_type"),
                    "organism": td.get("organism"),
                    "uniprot": [c.get("accession") for c in td.get("target_components", []) if c.get("accession")],
                }

    ot_rows = []
    for a in ot_raw:
        tid = a.get("target_chembl_id")
        mid = a.get("molecule_chembl_id")
        if tid in ("CHEMBL3091", "CHEMBL4680051", None) or mid not in t25_map:
            continue
        tm = tcache.get(tid, {})
        if tm.get("target_type") not in ("SINGLE PROTEIN", "PROTEIN COMPLEX", "PROTEIN FAMILY"):
            continue
        ot_rows.append({
            "molecule_chembl_id": mid,
            "tc": t25_map[mid]["tc"],
            "target_chembl_id": tid,
            "target_pref_name": tm.get("pref_name"),
            "organism": tm.get("organism"),
            "uniprot": tm.get("uniprot", []),
            "standard_type": a.get("standard_type"),
            "standard_relation": a.get("standard_relation"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "pchembl_value": a.get("pchembl_value"),
        })
    print(f"  SORT1 top-25 analog off-target protein rows: {len(ot_rows)}", flush=True)
    for r in ot_rows[:25]:
        print(f"    {r['molecule_chembl_id']} (Tc={r['tc']}) -> {r['target_pref_name']} ({r['organism']}) {r['standard_type']} {r['standard_relation']} {r['standard_value']} {r['standard_units']} pChEMBL={r['pchembl_value']}", flush=True)

    return ranked[:40], ot_rows


def main():
    pc_records = resolve_pubchem_neighbors()
    ch_top30, ch_rows = resolve_chembl_top_neighbors()
    s1_ligs, s1_ot = resolve_sort1_space()

    out = {
        "query_freebase_smiles": FB_SMILES,
        "pubchem_80_active_neighbors": pc_records,
        "chembl_top30_neighbors": ch_top30,
        "chembl_top30_protein_activities": ch_rows,
        "chembl_sort1_top40_ligands": s1_ligs,
        "chembl_sort1_analog_offtargets": s1_ot,
    }
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nSAVED -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
