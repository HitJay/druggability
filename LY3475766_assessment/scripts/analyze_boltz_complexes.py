import json
import os
import numpy as np
from Bio.PDB import PDBParser, Superimposer

BASE = "/das/user/QYJI/druggability/LY3475766_assessment/boltz_outputs"
OUT_JSON = "/das/user/QYJI/druggability/LY3475766_assessment/output/boltz2_structural_analysis.json"

parser = PDBParser(QUIET=True)

def load_conf(name):
    p = os.path.join(BASE, name, f"confidence_{name}_model_0.json")
    return json.load(open(p))

def heavy_atoms(chain):
    return [a for r in chain.get_residues() for a in r.get_atoms() if a.element != "H"]

def min_dist_and_contacts(chain1, chain2, cutoff=4.5, offset1=0, offset2=0):
    a1 = heavy_atoms(chain1)
    a2 = heavy_atoms(chain2)
    c1 = np.array([a.get_coord() for a in a1])
    c2 = np.array([a.get_coord() for a in a2])
    # Pairwise distances
    dmat = np.linalg.norm(c1[:, None, :] - c2[None, :, :], axis=-1)
    min_d = float(dmat.min())
    i_idx, j_idx = np.where(dmat < cutoff)
    res1 = sorted({a1[i].get_parent().get_id()[1] + offset1 for i in i_idx})
    res2 = sorted({a2[j].get_parent().get_id()[1] + offset2 for j in j_idx})
    return round(min_d, 2), res1, res2

results = {}
for name in ["angptl3_8_fab", "angptl8_lilrb2", "angptl8_pirb"]:
    c = load_conf(name)
    print(f"=== {name} ===")
    print(f"  confidence={c['confidence_score']:.3f}, iptm={c['iptm']:.3f}, ptm={c['ptm']:.3f}, complex_plddt={c['complex_plddt']:.3f}")
    results[name] = {
        "confidence_score": round(c["confidence_score"], 4),
        "iptm": round(c["iptm"], 4),
        "ptm": round(c["ptm"], 4),
        "complex_plddt": round(c["complex_plddt"], 4),
        "pair_chains_iptm": c.get("pair_chains_iptm", {}),
    }

s_fab = parser.get_structure("fab", os.path.join(BASE, "angptl3_8_fab/angptl3_8_fab_model_0.pdb"))[0]
s_lil = parser.get_structure("lil", os.path.join(BASE, "angptl8_lilrb2/angptl8_lilrb2_model_0.pdb"))[0]
s_pir = parser.get_structure("pir", os.path.join(BASE, "angptl8_pirb/angptl8_pirb_model_0.pdb"))[0]

# 1. Contacts in angptl3_8_fab (A=hA8+21, B=hA3+16, C=hA3+16, H=VH, L=VL)
d_a8_vh, r_a8_vh, _ = min_dist_and_contacts(s_fab["A"], s_fab["H"], 4.5, 21, 0)
d_a8_vl, r_a8_vl, _ = min_dist_and_contacts(s_fab["A"], s_fab["L"], 4.5, 21, 0)
d_a3b_vh, r_a3b_vh, _ = min_dist_and_contacts(s_fab["B"], s_fab["H"], 4.5, 16, 0)
d_a3c_vh, r_a3c_vh, _ = min_dist_and_contacts(s_fab["C"], s_fab["H"], 4.5, 16, 0)
d_a8_a3b, r_a8_a3b, _ = min_dist_and_contacts(s_fab["A"], s_fab["B"], 4.5, 21, 16)
d_a8_a3c, r_a8_a3c, _ = min_dist_and_contacts(s_fab["A"], s_fab["C"], 4.5, 21, 16)

print("\n[angptl3_8_fab contacts <4.5 A]")
print(f"  ANGPTL8 vs VH (min={d_a8_vh} A): {r_a8_vh}")
print(f"  ANGPTL8 vs VL (min={d_a8_vl} A): {r_a8_vl}")
print(f"  ANGPTL3-B vs VH (min={d_a3b_vh} A): {r_a3b_vh}")
print(f"  ANGPTL3-C vs VH (min={d_a3c_vh} A): {r_a3c_vh}")
print(f"  ANGPTL8 vs ANGPTL3-B (min={d_a8_a3b} A): {r_a8_a3b}")
print(f"  ANGPTL8 vs ANGPTL3-C (min={d_a8_a3c} A): {r_a8_a3c}")

# 2. Contacts in angptl8_lilrb2 and angptl8_pirb
d_a8_lil, r_a8_lil, r_lil_a8 = min_dist_and_contacts(s_lil["A"], s_lil["B"], 4.5, 21, 21)
d_a8_pir, r_a8_pir, r_pir_a8 = min_dist_and_contacts(s_pir["A"], s_pir["B"], 4.5, 21, 24)
print("\n[Receptor contacts <4.5 A]")
print(f"  hANGPTL8 vs LILRB2 (min={d_a8_lil} A): ANGPTL8={r_a8_lil} | LILRB2={r_lil_a8}")
print(f"  mANGPTL8 vs PirB (min={d_a8_pir} A): ANGPTL8={r_a8_pir} | PirB={r_pir_a8}")

# 3. Kabsch superposition on ANGPTL8 C-alpha (residues 22-198 -> boltz 1-177)
def superpose_and_measure(ref_model, mob_model, ca_range=(1, 177)):
    ref_cas = [r["CA"] for r in ref_model["A"].get_residues() if ca_range[0] <= r.get_id()[1] <= ca_range[1] and "CA" in r]
    mob_cas = [r["CA"] for r in mob_model["A"].get_residues() if ca_range[0] <= r.get_id()[1] <= ca_range[1] and "CA" in r]
    sup = Superimposer()
    sup.set_atoms(ref_cas, mob_cas)
    sup.apply(list(mob_model.get_atoms()))
    rmsd = round(sup.rms, 2)
    d_fab_h, _, _ = min_dist_and_contacts(ref_model["H"], mob_model["B"], 4.5)
    d_fab_l, _, _ = min_dist_and_contacts(ref_model["L"], mob_model["B"], 4.5)
    d_a3_b, _, _ = min_dist_and_contacts(ref_model["B"], mob_model["B"], 4.5)
    d_a3_c, _, _ = min_dist_and_contacts(ref_model["C"], mob_model["B"], 4.5)
    return rmsd, min(d_fab_h, d_fab_l), d_fab_h, d_fab_l, min(d_a3_b, d_a3_c)

# Align on full ANGPTL8 (1-177) and also on N-term (15-55) / C-term (110-177)
for label, rng in [("full_ANGPTL8", (1, 177)), ("C_term_130_198", (109, 177))]:
    s_lil_copy = parser.get_structure("lil2", os.path.join(BASE, "angptl8_lilrb2/angptl8_lilrb2_model_0.pdb"))[0]
    s_pir_copy = parser.get_structure("pir2", os.path.join(BASE, "angptl8_pirb/angptl8_pirb_model_0.pdb"))[0]
    rmsd_l, d_fab_l, d_vh_l, d_vl_l, d_a3_l = superpose_and_measure(s_fab, s_lil_copy, rng)
    rmsd_p, d_fab_p, d_vh_p, d_vl_p, d_a3_p = superpose_and_measure(s_fab, s_pir_copy, rng)
    print(f"\n[Superposition on {label}]")
    print(f"  LILRB2: ANGPTL8 CA-RMSD={rmsd_l} A | min(Fab, LILRB2)={d_fab_l} A (VH={d_vh_l}, VL={d_vl_l}) | min(ANGPTL3, LILRB2)={d_a3_l} A")
    print(f"  PirB:   ANGPTL8 CA-RMSD={rmsd_p} A | min(Fab, PirB)={d_fab_p} A (VH={d_vh_p}, VL={d_vl_p}) | min(ANGPTL3, PirB)={d_a3_p} A")
    results[f"superpose_{label}"] = {
        "lilrb2": {"rmsd_A": rmsd_l, "min_dist_fab_receptor_A": d_fab_l, "min_dist_angptl3_receptor_A": d_a3_l},
        "pirb": {"rmsd_A": rmsd_p, "min_dist_fab_receptor_A": d_fab_p, "min_dist_angptl3_receptor_A": d_a3_p},
    }

results["contacts"] = {
    "angptl8_vs_vh": {"min_A": d_a8_vh, "angptl8_res": r_a8_vh},
    "angptl8_vs_vl": {"min_A": d_a8_vl, "angptl8_res": r_a8_vl},
    "angptl3_b_vs_vh": {"min_A": d_a3b_vh, "angptl3_res": r_a3b_vh},
    "angptl8_vs_lilrb2": {"min_A": d_a8_lil, "angptl8_res": r_a8_lil, "lilrb2_res": r_lil_a8},
    "angptl8_vs_pirb": {"min_A": d_a8_pir, "angptl8_res": r_a8_pir, "pirb_res": r_pir_a8},
}

with open(OUT_JSON, "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved:", OUT_JSON)
