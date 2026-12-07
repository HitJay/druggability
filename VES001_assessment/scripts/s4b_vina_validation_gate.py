"""Step 4: Validation-gate Vina docking across SORT1 anchor + 7 candidate off-target pockets.
Each pocket runs:
  1. Co-crystal native ligand redocking gate (centroid shift < 3.0 A)
  2. VES-001 (pH 7.4 zwitterion) 3-run independent Vina docking (exhaustiveness=16)
  3. Special geometry audit for SORT1 (4N7E): VES-001 carboxylate to Arg292 salt-bridge distance
"""
import json
import math
import os
import subprocess
from statistics import mean, stdev

from vina import Vina

PDB_DIR = "/das/user/QYJI/druggability/VES001_assessment/data/pdbs"
DOCK_DIR = "/das/user/QYJI/druggability/VES001_assessment/data/docking"
os.makedirs(DOCK_DIR, exist_ok=True)
OUT_JSON = "/das/user/QYJI/druggability/VES001_assessment/data/s4_vina_results.json"
OBABEL = "/das/user/QYJI/druggability/.venv/bin/obabel"

# Pocket definitions:
# (gene, pdb_id, lig_code, lig_chain, keep_chains, keep_cofactors, box_size, role)
POCKETS = [
    ("SORT1", "4N7E", "2JQ", "A", ["A"], [], 22, "Positive Control (Anchor, NTIS1)"),
    ("PYGL", "2ATI", "IHU", "A", ["A", "B"], [], 24, "ChEMBL substruct neighbor (Tc=0.307, 25 nM)"),
    ("PRMT5", "4X61", "3XV", "A", ["A"], ["SAM"], 22, "ChEMBL isochroman neighbor (Tc=0.342, 230 nM)"),
    ("PIR", "5JCT", "6JQ", "A", ["A"], ["FE", "FE2"], 22, "ChEMBL isochroman neighbor (Tc=0.299, 27 nM)"),
    ("MGLL", "5ZUN", "9JX", "A", ["A"], [], 22, "ChEMBL isochroman neighbor (Tc=0.271, 78 nM)"),
    ("KLKB1", "5TJX", "GBT", "A", ["A"], [], 22, "ChEMBL isochroman neighbor (Tc=0.295, 550 nM)"),
    ("KHK", "6W0Z", "S6D", "A", ["A"], [], 22, "PubChem/BindingDB misannotation audit"),
    ("EGFR", "4HJO", "AQ4", "A", ["A"], [], 22, "TargetMol catalog noise audit"),
]


def parse_pdb_coords(lines, heavy_only=True):
    coords = []
    for ln in lines:
        if ln.startswith(("ATOM  ", "HETATM")):
            elem = ln[76:78].strip() if len(ln) >= 78 else ""
            atom_name = ln[12:16].strip()
            if heavy_only and (elem == "H" or atom_name.startswith("H")):
                continue
            x = float(ln[30:38])
            y = float(ln[38:46])
            z = float(ln[46:54])
            coords.append((x, y, z, atom_name, ln[17:20].strip(), ln[21], ln[22:26].strip()))
    return coords


def parse_pdbqt_first_pose_heavy(pdbqt_str):
    coords = []
    in_model1 = False
    has_model = "MODEL " in pdbqt_str
    for ln in pdbqt_str.splitlines():
        if has_model:
            if ln.startswith("MODEL 1"):
                in_model1 = True
                continue
            if ln.startswith("ENDMDL") and in_model1:
                break
            if not in_model1:
                continue
        if ln.startswith(("ATOM  ", "HETATM")):
            atype = ln[77:79].strip() if len(ln) >= 79 else ""
            aname = ln[12:16].strip()
            if atype in ("H", "HD") or aname.startswith("H"):
                continue
            x = float(ln[30:38])
            y = float(ln[38:46])
            z = float(ln[46:54])
            coords.append((x, y, z, aname, atype))
    return coords


def centroid(coords):
    n = len(coords)
    return (
        sum(c[0] for c in coords) / n,
        sum(c[1] for c in coords) / n,
        sum(c[2] for c in coords) / n,
    )


def dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def run_cmd(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return p.stdout


def prep_pocket(gene, pdb_id, lig_code, lig_chain, keep_chains, keep_cofactors):
    src = os.path.join(PDB_DIR, f"{pdb_id}.pdb")
    with open(src) as f:
        lines = f.readlines()

    rec_lines = []
    lig_lines = []
    for ln in lines:
        if ln.startswith("ATOM  "):
            ch = ln[21]
            alt = ln[16]
            if ch in keep_chains and alt in (" ", "A"):
                rec_lines.append(ln)
        elif ln.startswith("HETATM"):
            res = ln[17:20].strip()
            ch = ln[21]
            alt = ln[16]
            if res == lig_code and ch == lig_chain and alt in (" ", "A"):
                lig_lines.append(ln)
            elif res in keep_cofactors and ch in keep_chains and alt in (" ", "A"):
                rec_lines.append(ln)

    assert len(lig_lines) > 0, f"No ligand {lig_code} in chain {lig_chain} of {pdb_id}"
    rec_pdb = os.path.join(DOCK_DIR, f"{gene}_{pdb_id}_rec.pdb")
    lig_pdb = os.path.join(DOCK_DIR, f"{gene}_{pdb_id}_lig.pdb")
    rec_pdbqt = os.path.join(DOCK_DIR, f"{gene}_{pdb_id}_rec.pdbqt")
    lig_pdbqt = os.path.join(DOCK_DIR, f"{gene}_{pdb_id}_lig.pdbqt")

    with open(rec_pdb, "w") as f:
        f.writelines(rec_lines)
    with open(lig_pdb, "w") as f:
        f.writelines(lig_lines)

    run_cmd([OBABEL, rec_pdb, "-O", rec_pdbqt, "-xr", "-p", "7.4"])
    run_cmd([OBABEL, lig_pdb, "-O", lig_pdbqt, "-p", "7.4"])

    lig_coords = parse_pdb_coords(lig_lines, heavy_only=True)
    center = centroid(lig_coords)
    return rec_pdb, rec_pdbqt, lig_pdbqt, center, lig_coords


def check_sort1_arg292(rec_pdb, pose_pdbqt_str):
    """Compute minimum distance from VES-001 oxygen atoms to SORT1 Arg292 guanidinium N atoms."""
    with open(rec_pdb) as f:
        rec_coords = parse_pdb_coords(f.readlines(), heavy_only=True)
    arg_n = [c for c in rec_coords if c[4] == "ARG" and c[6] in ("292", "325") and c[3] in ("NH1", "NH2", "NE")]
    pose_o = [c for c in parse_pdbqt_first_pose_heavy(pose_pdbqt_str) if c[4].startswith("O") or c[3].startswith("O")]
    if not arg_n or not pose_o:
        return None
    best = min(
        (dist(o, a), a[4] + a[6] + ":" + a[3], o[3])
        for o in pose_o
        for a in arg_n
    )
    return {"min_dist_A": round(best[0], 2), "receptor_atom": best[1], "ligand_atom": best[2]}


def main():
    ves_sdf = os.path.join(DOCK_DIR, "ves001_zwitterion.sdf")
    ves_pdbqt = os.path.join(DOCK_DIR, "ves001_zwitterion.pdbqt")
    run_cmd([OBABEL, ves_sdf, "-O", ves_pdbqt])

    results = []
    for gene, pdb_id, lig_code, lig_chain, keep_chains, keep_cofactors, box, role in POCKETS:
        print(f"\n=== Docking {gene} ({pdb_id}, lig={lig_code}) ===", flush=True)
        rec_pdb, rec_pdbqt, lig_pdbqt, center, native_coords = prep_pocket(
            gene, pdb_id, lig_code, lig_chain, keep_chains, keep_cofactors
        )
        cx, cy, cz = [round(v, 3) for v in center]

        # 1. Native redock gate
        v = Vina(sf_name="vina", cpu=8, verbosity=0)
        v.set_receptor(rec_pdbqt)
        v.set_ligand_from_file(lig_pdbqt)
        v.compute_vina_maps(center=[cx, cy, cz], box_size=[box, box, box])
        v.dock(exhaustiveness=16, n_poses=5)
        native_score = round(float(v.energies(n_poses=1)[0][0]), 2)
        native_pose_str = v.poses(n_poses=1)
        redock_coords = parse_pdbqt_first_pose_heavy(native_pose_str)
        redock_c = centroid(redock_coords)
        centroid_shift = round(dist(center, redock_c), 2)
        gate_pass = centroid_shift < 3.0

        # 2. VES-001 3-run docking
        ves_scores = []
        best_pose_str = None
        best_score = 999.0
        for run_i in range(3):
            v2 = Vina(sf_name="vina", cpu=8, verbosity=0)
            v2.set_receptor(rec_pdbqt)
            v2.set_ligand_from_file(ves_pdbqt)
            v2.compute_vina_maps(center=[cx, cy, cz], box_size=[box, box, box])
            v2.dock(exhaustiveness=16, n_poses=5)
            sc = float(v2.energies(n_poses=1)[0][0])
            ves_scores.append(round(sc, 2))
            if sc < best_score:
                best_score = sc
                best_pose_str = v2.poses(n_poses=1)

        pose_out = os.path.join(DOCK_DIR, f"{gene}_{pdb_id}_ves001_best.pdbqt")
        with open(pose_out, "w") as f:
            f.write(best_pose_str)

        ves_coords = parse_pdbqt_first_pose_heavy(best_pose_str)
        ves_to_native_c = round(dist(center, centroid(ves_coords)), 2)
        ves_mean = round(mean(ves_scores), 2)
        ves_sd = round(stdev(ves_scores), 2) if len(ves_scores) > 1 else 0.0
        delta_vs_native = round(ves_mean - native_score, 2)

        extra = {}
        if gene == "SORT1":
            extra["sort1_arg292_contact"] = check_sort1_arg292(rec_pdb, best_pose_str)

        row = {
            "gene": gene,
            "pdb_id": pdb_id,
            "native_ligand": lig_code,
            "role": role,
            "box_center": [cx, cy, cz],
            "box_size": box,
            "native_redock_score_kcal": native_score,
            "native_redock_centroid_shift_A": centroid_shift,
            "gate_pass": gate_pass,
            "ves001_scores_3runs_kcal": ves_scores,
            "ves001_mean_score_kcal": ves_mean,
            "ves001_sd_kcal": ves_sd,
            "delta_ves001_minus_native_kcal": delta_vs_native,
            "ves001_centroid_to_native_A": ves_to_native_c,
            **extra,
        }
        results.append(row)
        print(
            f"  Gate={'PASS' if gate_pass else 'FAIL'} (shift={centroid_shift} A) | "
            f"Native={native_score} kcal/mol | VES001={ves_mean} +/- {ves_sd} (runs={ves_scores}) | "
            f"dScore={delta_vs_native:+.2f} | dist={ves_to_native_c} A | extra={extra}",
            flush=True,
        )

    with open(OUT_JSON, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSAVED -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
