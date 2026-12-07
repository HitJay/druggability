"""Fast Step 1B: PubChem exact CIDs + lower-threshold 2D similarity (80%),
ChEMBL similarity (down to 40%) + key-pharmacophore substructure search,
and ChEMBL SORT1 (Q99523) chemical space off-target mining.
"""
import json
import os
import time
import urllib.parse
from collections import defaultdict

import requests
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdMolDescriptors, rdFingerprintGenerator

MORGAN_GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
DATA_DIR = "/das/user/QYJI/druggability/VES001_assessment/data"
os.makedirs(DATA_DIR, exist_ok=True)
OUT_JSON = os.path.join(DATA_DIR, "s1_curation_and_similarity.json")

SMILES_MCE_SALT = "OC([C@@H](NCC1=CC=C(CCOC2)C2=C1)CCC(C)(C)C)=O.O=S(O)(C)=O"
SMILES_TMOL_SALT = "S(C)(=O)(=O)O.C(N[C@@H](CCC(C)(C)C)C(O)=O)C=1C=C2C(=CC1)CCOC2"
FB_SMILES = "CC(C)(C)CC[C@H](NCc1ccc2c(c1)COCC2)C(=O)O"

CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Hermes-Druggability-VES001/1.0"})


def get_json(url, timeout=30, retries=2):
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
            return {"_http_status": r.status_code}
        except Exception as e:
            if attempt == retries - 1:
                return {"_error": str(e)}
            time.sleep(2)
    return None


def fp(mol):
    return MORGAN_GEN.GetFingerprint(mol)


def main():
    m_mce = Chem.MolFromSmiles(SMILES_MCE_SALT)
    m_tmol = Chem.MolFromSmiles(SMILES_TMOL_SALT)
    fb = Chem.MolFromSmiles(FB_SMILES)
    q_fp = fp(fb)

    curation = {
        "mce_salt_smiles": SMILES_MCE_SALT,
        "targetmol_salt_smiles": SMILES_TMOL_SALT,
        "mce_equals_targetmol": Chem.MolToInchiKey(m_mce) == Chem.MolToInchiKey(m_tmol),
        "salt_inchikey": Chem.MolToInchiKey(m_mce),
        "salt_formula": rdMolDescriptors.CalcMolFormula(m_mce),
        "salt_mw": round(Descriptors.MolWt(m_mce), 2),
        "freebase_canonical_smiles": Chem.MolToSmiles(fb, isomericSmiles=True),
        "freebase_inchikey": Chem.MolToInchiKey(fb),
        "freebase_formula": rdMolDescriptors.CalcMolFormula(fb),
        "freebase_mw": round(Descriptors.MolWt(fb), 2),
        "freebase_heavy_atoms": fb.GetNumHeavyAtoms(),
        "freebase_chiral_centers": Chem.FindMolChiralCenters(fb, includeUnassigned=True),
        "freebase_clogp": round(Descriptors.MolLogP(fb), 2),
        "freebase_tpsa": round(Descriptors.TPSA(fb), 2),
        "freebase_hbd": rdMolDescriptors.CalcNumHBD(fb),
        "freebase_hba": rdMolDescriptors.CalcNumHBA(fb),
        "freebase_rotbonds": rdMolDescriptors.CalcNumRotatableBonds(fb),
        "freebase_fsp3": round(rdMolDescriptors.CalcFractionCSP3(fb), 3),
    }

    print("=== 1. PubChem exact CIDs & synonyms ===", flush=True)
    pc_exact = {}
    for cid in [170973944, 176007379]:
        syn = get_json(f"{PUBCHEM_BASE}/compound/cid/{cid}/synonyms/JSON")
        syns = []
        if isinstance(syn, dict):
            infos = syn.get("InformationList", {}).get("Information", [])
            if infos:
                syns = infos[0].get("Synonym", [])[:20]
        asum = get_json(f"{PUBCHEM_BASE}/compound/cid/{cid}/assaysummary/JSON")
        n_rows = len(asum.get("Table", {}).get("Row", [])) if isinstance(asum, dict) and "Table" in asum else 0
        pc_exact[str(cid)] = {"synonyms": syns, "assay_rows": n_rows}
        print(f"  CID {cid}: assays={n_rows}, synonyms={syns[:8]}", flush=True)

    # PubChem 2D similarity at 85% and 80%
    print("=== 2. PubChem 2D similarity ===", flush=True)
    q_smi = urllib.parse.quote(FB_SMILES, safe="")
    pc_sim = {}
    for thr in [90, 85, 80]:
        d = get_json(f"{PUBCHEM_BASE}/compound/fastsimilarity_2d/smiles/{q_smi}/cids/JSON?Threshold={thr}&MaxRecords=200")
        cids = d.get("IdentifierList", {}).get("CID", []) if isinstance(d, dict) else []
        pc_sim[str(thr)] = cids
        print(f"  PubChem sim >= {thr}%: {len(cids)} CIDs", flush=True)

    # Check if any of the 80% PubChem neighbors have BioAssay actives (sample up to 40 excluding exact)
    pc_neighbor_actives = []
    cids_80 = [c for c in pc_sim.get("80", []) if c not in (0, 170973944, 176007379)]
    # Check which ones have assays via PubChem aids endpoint in one batch!
    if cids_80:
        batch_str = ",".join(str(c) for c in cids_80[:80])
        aids_d = get_json(f"{PUBCHEM_BASE}/compound/cid/{batch_str}/aids/JSON?aids_type=active", timeout=45)
        if isinstance(aids_d, dict) and "InformationList" in aids_d:
            for info in aids_d["InformationList"].get("Information", []):
                if info.get("AID"):
                    pc_neighbor_actives.append({"cid": info["CID"], "active_aids": info["AID"]})
    print(f"  PubChem 80% neighbors with ANY active BioAssay: {len(pc_neighbor_actives)}", flush=True)
    for item in pc_neighbor_actives[:10]:
        print("   ", item, flush=True)

    print("=== 3. ChEMBL similarity (40%) + pharmacophore substructures ===", flush=True)
    chembl_neighbors = {}
    sim_counts = {}
    for cutoff in [70, 60, 50, 40]:
        d = get_json(f"{CHEMBL_BASE}/similarity/{q_smi}/{cutoff}.json?limit=200", timeout=45)
        mols = d.get("molecules", []) if isinstance(d, dict) else []
        sim_counts[str(cutoff)] = len(mols)
        for m in mols:
            mid = m.get("molecule_chembl_id")
            ms = (m.get("molecule_structures") or {}).get("canonical_smiles")
            if mid and mid not in chembl_neighbors:
                rm = Chem.MolFromSmiles(ms) if ms else None
                tc = round(DataStructs.TanimotoSimilarity(q_fp, fp(rm)), 4) if rm else None
                chembl_neighbors[mid] = {
                    "molecule_chembl_id": mid,
                    "pref_name": m.get("pref_name"),
                    "source": f"similarity_{cutoff}",
                    "chembl_similarity": float(m.get("similarity", 0) or 0),
                    "rdkit_ecfp4_tanimoto": tc,
                    "smiles": ms,
                    "max_phase": m.get("max_phase"),
                }
    print("  ChEMBL similarity counts:", sim_counts, flush=True)

    # Substructure search for key motifs:
    # (a) 2-amino-5,5-dimethylhexanoic acid core: CC(C)(C)CCC(N)C(=O)O
    # (b) isochroman-7-ylmethylamine: NCc1ccc2c(c1)COCC2
    # (c) N-benzyl-leucine / N-benzyl-2-aminohexanoic acid pharmacophore (like AF38469/neurotensin C-term)
    substruct_queries = {
        "dimethylhexanoic_aminoacid": "CC(C)(C)CCC(N)C(=O)O",
        "isochroman_methylamine": "NCc1ccc2c(c1)COCC2",
        "isochroman_ring_amino": "NCCc1ccc2c(c1)COCC2",
        "benzyl_amino_acid_tbu": "CC(C)(C)CCC(NCc1ccccc1)C(=O)O",
    }
    substruct_counts = {}
    for label, ss in substruct_queries.items():
        q_ss = urllib.parse.quote(ss, safe="")
        d = get_json(f"{CHEMBL_BASE}/substructure/{q_ss}.json?limit=100", timeout=45)
        mols = d.get("molecules", []) if isinstance(d, dict) else []
        substruct_counts[label] = len(mols)
        for m in mols:
            mid = m.get("molecule_chembl_id")
            ms = (m.get("molecule_structures") or {}).get("canonical_smiles")
            if mid and mid not in chembl_neighbors:
                rm = Chem.MolFromSmiles(ms) if ms else None
                tc = round(DataStructs.TanimotoSimilarity(q_fp, fp(rm)), 4) if rm else None
                chembl_neighbors[mid] = {
                    "molecule_chembl_id": mid,
                    "pref_name": m.get("pref_name"),
                    "source": f"substructure_{label}",
                    "chembl_similarity": None,
                    "rdkit_ecfp4_tanimoto": tc,
                    "smiles": ms,
                    "max_phase": m.get("max_phase"),
                }
    print("  ChEMBL substructure counts:", substruct_counts, flush=True)

    sorted_nb = sorted(chembl_neighbors.values(), key=lambda x: (x["rdkit_ecfp4_tanimoto"] or 0), reverse=True)
    print(f"  Total unique ChEMBL neighbors (sim + substruct): {len(sorted_nb)}", flush=True)
    for m in sorted_nb[:12]:
        print(f"    {m['molecule_chembl_id']} ({m['source']}) Tc={m['rdkit_ecfp4_tanimoto']} name={m['pref_name']} | {m['smiles']}", flush=True)

    # Fetch activities for all ChEMBL neighbors (up to 60)
    top_nb = sorted_nb[:60]
    nb_map = {m["molecule_chembl_id"]: m for m in top_nb}
    nb_raw_acts = []
    for i in range(0, len(top_nb), 20):
        batch = [m["molecule_chembl_id"] for m in top_nb[i:i+20]]
        d = get_json(f"{CHEMBL_BASE}/activity.json?molecule_chembl_id__in={','.join(batch)}&limit=1000")
        if isinstance(d, dict):
            nb_raw_acts.extend(d.get("activities", []))

    uniq_tids = sorted({a.get("target_chembl_id") for a in nb_raw_acts if a.get("target_chembl_id")})
    tcache = {}
    for i in range(0, len(uniq_tids), 30):
        batch = uniq_tids[i:i+30]
        d = get_json(f"{CHEMBL_BASE}/target.json?target_chembl_id__in={','.join(batch)}&limit=100")
        if isinstance(d, dict):
            for td in d.get("targets", []):
                tid = td.get("target_chembl_id")
                tcache[tid] = {
                    "pref_name": td.get("pref_name"),
                    "target_type": td.get("target_type"),
                    "organism": td.get("organism"),
                    "uniprot_accessions": [c.get("accession") for c in td.get("target_components", []) if c.get("accession")],
                }

    nb_acts = []
    for a in nb_raw_acts:
        tid = a.get("target_chembl_id")
        mid = a.get("molecule_chembl_id")
        tm = tcache.get(tid, {})
        if tm.get("target_type") not in ("SINGLE PROTEIN", "PROTEIN COMPLEX", "PROTEIN FAMILY"):
            continue
        m = nb_map[mid]
        nb_acts.append({
            "molecule_chembl_id": mid,
            "source": m["source"],
            "rdkit_ecfp4_tanimoto": m["rdkit_ecfp4_tanimoto"],
            "target_chembl_id": tid,
            "target_pref_name": tm.get("pref_name"),
            "organism": tm.get("organism"),
            "uniprot_accessions": tm.get("uniprot_accessions", []),
            "assay_type": a.get("assay_type"),
            "standard_type": a.get("standard_type"),
            "standard_relation": a.get("standard_relation"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "pchembl_value": a.get("pchembl_value"),
            "document_chembl_id": a.get("document_chembl_id"),
        })

    by_tgt = defaultdict(list)
    for a in nb_acts:
        by_tgt[(a["target_chembl_id"], a["target_pref_name"], a["organism"])].append(a)
    print(f"  Neighborhood protein activity rows: {len(nb_acts)} across {len(by_tgt)} targets", flush=True)
    for (tid, tname, org), rows in sorted(by_tgt.items(), key=lambda kv: (-max((r["rdkit_ecfp4_tanimoto"] or 0) for r in kv[1]), -len(kv[1])))[:25]:
        max_tc = max((r["rdkit_ecfp4_tanimoto"] or 0) for r in rows)
        pvals = [float(r["pchembl_value"]) for r in rows if r["pchembl_value"] is not None]
        best_p = max(pvals) if pvals else None
        print(f"    {tid} | {tname} ({org}) | n={len(rows)} | max_Tc={max_tc:.3f} | best_pChEMBL={best_p}", flush=True)

    print("=== 4. ChEMBL SORT1 (Sortilin) chemical space ===", flush=True)
    td = get_json(f"{CHEMBL_BASE}/target/search.json?q=Sortilin&limit=20")
    sort1_tids = []
    if isinstance(td, dict):
        for t in td.get("targets", []):
            accs = [c.get("accession") for c in t.get("target_components", []) if c.get("accession")]
            if "Q99523" in accs or "Sortilin" in (t.get("pref_name") or ""):
                sort1_tids.append((t["target_chembl_id"], t.get("pref_name"), t.get("organism"), accs))
    print("  Sortilin targets in ChEMBL:", sort1_tids, flush=True)

    sort1_acts = []
    for tid, tname, org, accs in sort1_tids:
        if "Q99523" not in accs:
            continue
        offset = 0
        while True:
            d = get_json(f"{CHEMBL_BASE}/activity.json?target_chembl_id={tid}&limit=500&offset={offset}")
            if not isinstance(d, dict) or not d.get("activities"):
                break
            sort1_acts.extend(d["activities"])
            total = d.get("page_meta", {}).get("total_count", 0)
            offset += 500
            if offset >= total or offset >= 2000:
                break

    by_mol = {}
    for a in sort1_acts:
        mid = a.get("molecule_chembl_id")
        smi = a.get("canonical_smiles")
        if not mid or not smi:
            continue
        if mid not in by_mol:
            rm = Chem.MolFromSmiles(smi)
            tc = round(DataStructs.TanimotoSimilarity(q_fp, fp(rm)), 4) if rm else None
            by_mol[mid] = {
                "molecule_chembl_id": mid,
                "smiles": smi,
                "rdkit_ecfp4_tanimoto": tc,
                "best_pchembl": None,
                "sort1_records": 0,
            }
        by_mol[mid]["sort1_records"] += 1
        pv = a.get("pchembl_value")
        if pv is not None:
            pv = float(pv)
            if by_mol[mid]["best_pchembl"] is None or pv > by_mol[mid]["best_pchembl"]:
                by_mol[mid]["best_pchembl"] = pv

    ranked_s1 = sorted(by_mol.values(), key=lambda x: (x["rdkit_ecfp4_tanimoto"] or 0), reverse=True)
    print(f"  Human SORT1 (Q99523) unique ChEMBL ligands: {len(ranked_s1)}", flush=True)
    for m in ranked_s1[:12]:
        print(f"    {m['molecule_chembl_id']} | Tc={m['rdkit_ecfp4_tanimoto']} | best_pChEMBL={m['best_pchembl']} | {m['smiles']}", flush=True)

    # Off-targets of top 20 closest SORT1 ligands
    top20 = ranked_s1[:20]
    top20_map = {m["molecule_chembl_id"]: m for m in top20}
    s1_tids_only = {x[0] for x in sort1_tids}
    s1_ot_raw = []
    if top20:
        d = get_json(f"{CHEMBL_BASE}/activity.json?molecule_chembl_id__in={','.join(top20_map.keys())}&limit=1000")
        if isinstance(d, dict):
            s1_ot_raw = d.get("activities", [])
    ot_tids = sorted({a.get("target_chembl_id") for a in s1_ot_raw if a.get("target_chembl_id") and a.get("target_chembl_id") not in s1_tids_only})
    for i in range(0, len(ot_tids), 30):
        batch = [t for t in ot_tids[i:i+30] if t not in tcache]
        if not batch:
            continue
        d = get_json(f"{CHEMBL_BASE}/target.json?target_chembl_id__in={','.join(batch)}&limit=100")
        if isinstance(d, dict):
            for td in d.get("targets", []):
                tid = td.get("target_chembl_id")
                tcache[tid] = {
                    "pref_name": td.get("pref_name"),
                    "target_type": td.get("target_type"),
                    "organism": td.get("organism"),
                    "uniprot_accessions": [c.get("accession") for c in td.get("target_components", []) if c.get("accession")],
                }

    s1_ot = []
    for a in s1_ot_raw:
        tid = a.get("target_chembl_id")
        mid = a.get("molecule_chembl_id")
        if not tid or tid in s1_tids_only or mid not in top20_map:
            continue
        tm = tcache.get(tid, {})
        if tm.get("target_type") not in ("SINGLE PROTEIN", "PROTEIN COMPLEX", "PROTEIN FAMILY"):
            continue
        s1_ot.append({
            "molecule_chembl_id": mid,
            "rdkit_ecfp4_tanimoto": top20_map[mid]["rdkit_ecfp4_tanimoto"],
            "target_chembl_id": tid,
            "target_pref_name": tm.get("pref_name"),
            "organism": tm.get("organism"),
            "uniprot_accessions": tm.get("uniprot_accessions", []),
            "standard_type": a.get("standard_type"),
            "standard_relation": a.get("standard_relation"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "pchembl_value": a.get("pchembl_value"),
        })
    print(f"  SORT1 analog off-target protein records: {len(s1_ot)}", flush=True)
    for r in s1_ot[:20]:
        print(f"    {r['molecule_chembl_id']} (Tc={r['rdkit_ecfp4_tanimoto']}) -> {r['target_pref_name']} ({r['organism']}) {r['standard_type']} {r['standard_relation']} {r['standard_value']} {r['standard_units']} (pChEMBL={r['pchembl_value']})", flush=True)

    out = {
        "curation": curation,
        "pubchem_exact": pc_exact,
        "pubchem_similarity_counts": {k: len(v) for k, v in pc_sim.items()},
        "pubchem_80_neighbor_actives": pc_neighbor_actives,
        "chembl_similarity_counts": sim_counts,
        "chembl_substruct_counts": substruct_counts,
        "chembl_neighbors": sorted_nb,
        "chembl_neighbor_activities": nb_acts,
        "chembl_sort1_targets": sort1_tids,
        "chembl_sort1_ligands": ranked_s1[:50],
        "chembl_sort1_analog_offtargets": s1_ot,
    }
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nDONE -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
