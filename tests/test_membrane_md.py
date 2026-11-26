"""
tests/test_membrane_md.py — Unit tests for explicit phospholipid bilayer MD module (`druggability.membrane_md`).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from druggability.membrane_md import (
    MembraneMDResult,
    orient_pdb_in_membrane,
    render_membrane_sbatch,
    run_membrane_md,
)

SAMPLE_7QVM = (
    Path(__file__).resolve().parent.parent
    / "OXTR_assessment"
    / "structures"
    / "7QVM_active_complex.pdb"
)


def _make_synthetic_tm_pdb(path: Path) -> Path:
    """Create a synthetic 24-residue alpha-helix tilted along (1, 1, 1) plus a 3-res extracellular peptide."""
    lines = []
    serial = 1
    # Axis u = (1, 1, 1)/sqrt(3), build CA-like backbone atoms along u
    u = np.array([1.0, 1.0, 1.0]) / np.sqrt(3.0)
    for i in range(1, 25):
        res_name = "LEU" if 5 <= i <= 20 else "LYS"
        center = (i - 12.5) * 1.5 * u + np.array([40.0, -25.0, 80.0])
        for aname, offset in [
            ("N", np.array([-0.4, 0.0, 0.0])),
            ("CA", np.array([0.0, 0.0, 0.0])),
            ("C", np.array([0.5, 0.2, 0.0])),
            ("O", np.array([0.8, 0.6, 0.0])),
        ]:
            xyz = center + offset
            lines.append(
                f"ATOM  {serial:5d}  {aname:<3s} {res_name} R{i:4d}    "
                f"{xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}  1.00 20.00           {aname[0]:>2s}"
            )
            serial += 1
    lines.append("TER")
    # Extracellular peptide near i=24 end
    lig_base = 14.0 * 1.5 * u + np.array([40.0, -25.0, 80.0])
    for j in range(1, 4):
        xyz = lig_base + j * 1.2 * u
        lines.append(
            f"ATOM  {serial:5d}  CA  TYR L{j:4d}    "
            f"{xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}  1.00 20.00           C"
        )
        serial += 1
    lines.append("END\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_orient_principal_axis_centers_hydrophobic_belt(tmp_path: Path):
    in_pdb = _make_synthetic_tm_pdb(tmp_path / "tilted_tm.pdb")
    out_pdb = tmp_path / "oriented_tm.pdb"

    summary = orient_pdb_in_membrane(in_pdb, out_pdb, mode="principal_axis")
    assert summary.method == "principal_axis"
    assert summary.receptor_chain == "R"
    assert summary.matched_ca_atoms == 24
    assert abs(summary.hydrophobic_band_z_center_angstrom) < 1e-2
    assert summary.receptor_z_max_angstrom - summary.receptor_z_min_angstrom > 30.0
    assert out_pdb.exists()

    # Confirm ligand chain L sits on the +Z (extracellular) side after alignment
    lig_z = [
        float(l[46:54])
        for l in out_pdb.read_text().splitlines()
        if l.startswith("ATOM") and l[21] == "L"
    ]
    assert np.mean(lig_z) > 15.0


def test_orient_opm_kabsch_superposition(tmp_path: Path):
    in_pdb = _make_synthetic_tm_pdb(tmp_path / "raw_complex.pdb")
    ref_pdb = tmp_path / "opm_ref.pdb"
    # Generate an already Z-oriented reference via principal_axis, then prepend OPM thickness remark
    orient_pdb_in_membrane(in_pdb, ref_pdb, mode="principal_axis")
    ref_txt = "REMARK      1/2 of bilayer thickness:   15.8\n" + ref_pdb.read_text()
    ref_pdb.write_text(ref_txt, encoding="utf-8")

    aligned_pdb = tmp_path / "kabsch_aligned.pdb"
    summary = orient_pdb_in_membrane(in_pdb, aligned_pdb, mode="opm", opm_pdb_path=ref_pdb)
    assert summary.method == "opm_kabsch"
    assert summary.matched_ca_atoms == 24
    assert summary.kabsch_rmsd_angstrom is not None and summary.kabsch_rmsd_angstrom < 1e-3
    assert summary.opm_half_thickness_angstrom == pytest.approx(15.8)


@pytest.mark.skipif(not SAMPLE_7QVM.exists(), reason="7QVM sample PDB not present")
def test_orient_real_7qvm_offline_principal_axis(tmp_path: Path):
    out_pdb = tmp_path / "7qvm_pa.pdb"
    summary = orient_pdb_in_membrane(SAMPLE_7QVM, out_pdb, mode="principal_axis")
    assert summary.receptor_chain == "R"
    assert summary.matched_ca_atoms == 250
    assert -38.0 <= summary.receptor_z_min_angstrom <= -20.0
    assert 20.0 <= summary.receptor_z_max_angstrom <= 40.0
    assert abs(summary.hydrophobic_band_z_center_angstrom) < 3.0


def test_render_membrane_sbatch_and_cost():
    sbatch, est = render_membrane_sbatch(
        complex_pdb="/delete90d/qyji/oxtr_case/7QVM_active_complex.pdb",
        out_dir="/novo/projects/departments/ric/QYJI/oxtr_membrane_md",
        job_name="oxtr_popc_md",
        lipid_type="POPC",
        equil_ps=40.0,
        length_ns=0.2,
        partition="gpu",
        hours=0.25,
    )
    assert "#SBATCH --job-name=oxtr_popc_md" in sbatch
    assert "#SBATCH --partition=gpu" in sbatch
    assert "#SBATCH --gres=gpu:l4:1" in sbatch
    assert "druggability membrane-md" in sbatch
    assert "--lipid POPC" in sbatch
    assert est.estimated_usd_upper == pytest.approx(0.9776 * 0.25, rel=1e-3)


def test_membrane_md_result_summary_markdown_and_missing_file(tmp_path: Path):
    missing = run_membrane_md(tmp_path / "does_not_exist.pdb")
    assert missing.ok is False
    assert "not found" in (missing.error or "").lower()

    res = MembraneMDResult(
        ok=True,
        complex_name="7QVM_active_complex",
        lipid_type="POPC",
        orientation_method="opm_kabsch",
        receptor_chain="R",
        binder_chain="L",
        total_atoms=48210,
        n_lipids=128,
        n_waters=9650,
        equil_ps=50.0,
        length_ns=0.2,
        n_snapshots=10,
        mean_rec_rmsd=1.34,
        final_rec_rmsd=1.48,
        mean_binder_rmsd=1.12,
        final_binder_rmsd=1.21,
        bilayer_thickness_mean_angstrom=38.6,
        bilayer_thickness_std_angstrom=0.45,
        mean_delta_g=-64.2,
        std_delta_g=3.1,
        delta_g_trajectory=[-63.0, -65.4],
        ns_per_day=85.4,
        elapsed_seconds=142.0,
    )
    md_txt = res.summary_markdown()
    assert "POPC" in md_txt
    assert "38.60 ± 0.45 Å" in md_txt
    assert "-64.20 ± 3.10 kcal/mol" in md_txt
