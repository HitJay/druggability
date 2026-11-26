"""
druggability.membrane_md — 跨膜蛋白显式磷脂双分子层全原子动力学模块 (Explicit Lipid Bilayer MD)

核心物理能力与工程闭环:
- 跨膜取向对齐 (Membrane Z-Orientation):
    1. OPM (Orientations of Proteins in Membranes) Kabsch 三维刚体对齐 (`--opm-pdb` 本地或在线自动拉取)；
    2. 离线跨膜螺旋主轴 + 疏水核心带自校准 (`principal_axis` fallback，适配无网络计算节点与从头预测复合物)。
- 显式磷脂双分子层嵌入 (OpenMM `Modeller.addMembrane` + `lipid17` / `ff14SB` / `tip3pfb`):
    支持 `POPC`, `POPE`, `DOPC`, `DMPC`, `DPPC`, `DLPC`, `DLPE` + 0.15 M NaCl 生理离子环境；
    可选叠加 OpenFF 2.1.0 小分子配体 (`--ligand-sdf` / `--ligand-pdb`)。
- 各向异性膜恒压器 (`MonteCarloMembraneBarostat`, XYIsotropic, ZFree, 零表面张力) + 两阶段平衡:
    Stage 1 (融膜平衡): 谐振约束蛋白与配体重原子 ($k=5.0\\text{ kcal/mol/\\AA}^2$)，令磷脂酰基尾链包裹跨膜螺旋；
    Stage 2 (无约束生产采样): 全原子自由演化，输出受体跨膜区骨架 RMSD、配体/多肽 RMSD、双分子层厚度 (P–P 间距) 及界面系综 MM/GBSA 结合能。
- 原生联动 `marjorie` AWS Slurm (`render_membrane_sbatch` + `nnjr` 预估成本)。
"""

from __future__ import annotations

import json
import logging
import math
import os
import subprocess
import tempfile
import time
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import marjorie

logger = logging.getLogger(__name__)

SUPPORTED_LIPIDS = ("POPC", "POPE", "DOPC", "DMPC", "DPPC", "DLPC", "DLPE")
HYDROPHOBIC_RESIDUES = frozenset({"ALA", "VAL", "ILE", "LEU", "MET", "PHE", "TRP", "PRO"})

DEFAULT_OPENMM_PYTHON = Path(
    os.getenv(
        "OPENMM_PYTHON",
        "/data/user/QYJI/micromamba/envs/openfe-md/bin/python",
    )
)
DEFAULT_WORKER_SCRIPT = Path(__file__).parent / "membrane_md_worker.py"


def resolve_openmm_python(explicit: str | Path | None = None) -> Path:
    """Resolve an executable Python interpreter that has `openmm` + `pdbfixer`."""
    if explicit:
        return Path(explicit)
    env_override = os.getenv("OPENMM_PYTHON")
    if env_override and Path(env_override).exists():
        return Path(env_override)

    import sys

    candidates = [
        Path(sys.executable),
        DEFAULT_OPENMM_PYTHON,
        Path("/novo/users/qyji/Projects/druggability/.venv/bin/python"),
        Path("/das/user/QYJI/druggability/.venv/bin/python"),
    ]
    for cand in candidates:
        if not cand.exists():
            continue
        try:
            proc = subprocess.run(
                [str(cand), "-c", "import openmm, pdbfixer"],
                capture_output=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                return cand
        except Exception:
            continue
    return DEFAULT_OPENMM_PYTHON


@dataclass
class OrientationSummary:
    """跨膜取向对齐元数据"""

    method: str  # 'opm_kabsch', 'principal_axis', or 'none'
    receptor_chain: str
    matched_ca_atoms: int
    kabsch_rmsd_angstrom: float | None
    receptor_z_min_angstrom: float
    receptor_z_max_angstrom: float
    hydrophobic_band_z_center_angstrom: float
    opm_half_thickness_angstrom: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MembraneMDResult:
    """显式磷脂双分子层 MD 与界面系综评估结果"""

    ok: bool
    complex_name: str
    lipid_type: str
    orientation_method: str
    receptor_chain: str
    binder_chain: str | None
    total_atoms: int
    n_lipids: int
    n_waters: int
    equil_ps: float
    length_ns: float
    n_snapshots: int
    mean_rec_rmsd: float = 0.0
    final_rec_rmsd: float = 0.0
    mean_binder_rmsd: float | None = None
    final_binder_rmsd: float | None = None
    bilayer_thickness_mean_angstrom: float = 0.0
    bilayer_thickness_std_angstrom: float = 0.0
    mean_delta_g: float | None = None
    std_delta_g: float | None = None
    delta_g_trajectory: list[float] = field(default_factory=list)
    ns_per_day: float = 0.0
    oriented_pdb: str = ""
    membrane_system_pdb: str = ""
    production_dcd: str = ""
    simulation_log: str = ""
    result_json: str = ""
    elapsed_seconds: float = 0.0
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def summary_markdown(self) -> str:
        if not self.ok:
            return f"**Explicit Membrane MD Failed**: {self.error}"

        lines = [
            f"### Explicit `{self.lipid_type}` Bilayer All-Atom MD: `{self.complex_name}`",
            f"- **Membrane Orientation**: `{self.orientation_method}` (Receptor chain `{self.receptor_chain}`, Binder `{self.binder_chain or 'apo'}`)",
            f"- **System Composition**: **{self.total_atoms:,} atoms** (**{self.n_lipids} `{self.lipid_type}` lipids**, {self.n_waters:,} waters + 0.15 M NaCl)",
            f"- **Bilayer P–P Thickness**: **`{self.bilayer_thickness_mean_angstrom:.2f} ± {self.bilayer_thickness_std_angstrom:.2f} Å`** (`MonteCarloMembraneBarostat`, 310 K, 1 bar, γ=0)",
            f"- **Receptor Backbone RMSD**: Mean = **`{self.mean_rec_rmsd:.2f} Å`**, Final = **`{self.final_rec_rmsd:.2f} Å`**",
        ]
        if self.mean_binder_rmsd is not None and self.final_binder_rmsd is not None:
            lines.append(
                f"- **Binder Backbone/Heavy RMSD**: Mean = **`{self.mean_binder_rmsd:.2f} Å`**, Final = **`{self.final_binder_rmsd:.2f} Å`**"
            )
        if self.mean_delta_g is not None and self.std_delta_g is not None:
            lines.append(
                rf"- **Ensemble Interface $\langle \Delta G_\text{{GBn2}} \rangle$**: **`{self.mean_delta_g:.2f} ± {self.std_delta_g:.2f} kcal/mol`** ({self.n_snapshots} snapshots)"
            )
        lines.append(
            f"- **Sampling & Throughput**: `{self.equil_ps:.0f} ps` restrained membrane melt + `{self.length_ns:.3f} ns` unrestrained NPT (**`{self.ns_per_day:.1f} ns/day`**, wall `{self.elapsed_seconds:.1f} s`)"
        )
        return "\n".join(lines)


# ── Pure-Python / NumPy Membrane Z-Orientation (stdlib + numpy only, fast & unit-testable) ──


def _parse_pdb_atom_coords(pdb_text: str) -> list[dict[str, Any]]:
    atoms: list[dict[str, Any]] = []
    for idx, line in enumerate(pdb_text.splitlines()):
        if line.startswith(("ATOM  ", "HETATM")) and len(line) >= 54:
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
            except ValueError:
                continue
            atoms.append(
                {
                    "line_idx": idx,
                    "record": line[:6].strip(),
                    "atom_name": line[12:16].strip(),
                    "res_name": line[17:20].strip(),
                    "chain": line[21].strip() or "A",
                    "res_seq": int(line[22:26].strip()),
                    "xyz": (x, y, z),
                }
            )
    return atoms


def _kabsch_rotation(P, Q):
    """Find optimal proper rotation matrix R and translation t mapping P -> Q (row vectors)."""
    import numpy as np

    p_mean = P.mean(axis=0)
    q_mean = Q.mean(axis=0)
    P_c = P - p_mean
    Q_c = Q - q_mean
    H = P_c.T @ Q_c
    U, _S, Vt = np.linalg.svd(H)
    det = float(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1.0, 1.0, 1.0 if det >= 0 else -1.0])
    R = Vt.T @ D @ U.T
    P_aligned = P_c @ R.T + q_mean
    rmsd = float(np.sqrt(np.mean(np.sum((P_aligned - Q) ** 2, axis=1))))
    return R, p_mean, q_mean, rmsd


def fetch_opm_pdb_text(pdb_id: str, timeout: float = 8.0) -> str:
    """Download OPM pre-oriented PDB text from the public OPM Google Cloud bucket."""
    clean = pdb_id.strip().lower()
    if len(clean) != 4 or not clean.isalnum():
        raise ValueError(f"Invalid 4-char PDB code for OPM lookup: {pdb_id!r}")
    url = f"https://storage.googleapis.com/opm-assets/pdb/{clean}.pdb"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def orient_pdb_in_membrane(
    input_pdb: str | Path,
    out_pdb: str | Path,
    *,
    receptor_chain: str | None = None,
    mode: str = "auto",
    opm_pdb_id: str | None = None,
    opm_pdb_path: str | Path | None = None,
) -> OrientationSummary:
    """
    Orient a transmembrane receptor (and all co-bound chains/ligands rigidly) so the
    bilayer normal lies along the Z axis and the hydrophobic core is centered at Z = 0.

    Modes:
      - 'auto': try OPM Kabsch superposition if `opm_pdb_path` or a 4-char `opm_pdb_id`
                (or filename prefix like `7QVM_...`) is available; fall back to offline
                hydrophobic principal-axis alignment (`principal_axis`).
      - 'opm': require OPM reference (`opm_pdb_path` or `opm_pdb_id`).
      - 'principal_axis': offline SVD helix-bundle axis alignment + hydrophobic CA Z-centering.
      - 'none': keep input coordinates unchanged.
    """
    import numpy as np

    if mode not in ("auto", "opm", "principal_axis", "none"):
        raise ValueError(f"Unsupported orientation mode: {mode!r}")

    in_path = Path(input_pdb)
    raw_text = in_path.read_text(encoding="utf-8", errors="replace")
    lines = raw_text.splitlines()
    atoms = _parse_pdb_atom_coords(raw_text)
    if not atoms:
        raise ValueError(f"No ATOM/HETATM coordinates found in {in_path}")

    # Pick primary receptor chain (largest standard ATOM count if unspecified)
    if receptor_chain is None:
        chain_counts: dict[str, int] = {}
        for a in atoms:
            if a["record"] == "ATOM":
                chain_counts[a["chain"]] = chain_counts.get(a["chain"], 0) + 1
        if not chain_counts:
            raise ValueError(f"No protein ATOM records found in {in_path}")
        receptor_chain = max(chain_counts.items(), key=lambda kv: kv[1])[0]

    rec_ca = [a for a in atoms if a["record"] == "ATOM" and a["chain"] == receptor_chain and a["atom_name"] == "CA"]
    if len(rec_ca) < 10:
        raise ValueError(f"Receptor chain {receptor_chain!r} has too few CA atoms ({len(rec_ca)})")

    if mode == "none":
        Path(out_pdb).write_text(raw_text, encoding="utf-8")
        zs = [a["xyz"][2] for a in rec_ca]
        hyd_zs = [a["xyz"][2] for a in rec_ca if a["res_name"] in HYDROPHOBIC_RESIDUES] or zs
        return OrientationSummary(
            method="none",
            receptor_chain=receptor_chain,
            matched_ca_atoms=len(rec_ca),
            kabsch_rmsd_angstrom=None,
            receptor_z_min_angstrom=round(float(min(zs)), 2),
            receptor_z_max_angstrom=round(float(max(zs)), 2),
            hydrophobic_band_z_center_angstrom=round(float(np.median(hyd_zs)), 2),
        )

    # Attempt OPM superposition first when mode in ('auto', 'opm')
    opm_text: str | None = None
    if mode in ("auto", "opm"):
        if opm_pdb_path:
            opm_text = Path(opm_pdb_path).read_text(encoding="utf-8", errors="replace")
        else:
            inferred_id = opm_pdb_id
            if not inferred_id:
                stem4 = in_path.stem[:4]
                if len(stem4) == 4 and stem4[0].isdigit() and stem4.isalnum():
                    inferred_id = stem4
            if inferred_id:
                try:
                    opm_text = fetch_opm_pdb_text(inferred_id)
                except Exception as exc:
                    if mode == "opm":
                        raise RuntimeError(f"OPM fetch failed for {inferred_id}: {exc}") from exc
                    logger.info("OPM online lookup unavailable (%s); falling back to principal_axis.", exc)
            elif mode == "opm":
                raise ValueError("mode='opm' requires --opm-pdb-id or --opm-pdb-path")

    if opm_text:
        opm_half: float | None = None
        for l in opm_text.splitlines()[:10]:
            if "1/2 of bilayer thickness:" in l:
                try:
                    opm_half = float(l.split(":")[-1].strip())
                except ValueError:
                    pass
        opm_atoms = _parse_pdb_atom_coords(opm_text)
        # Match receptor chain first; if chain IDs differ in OPM, pick the OPM chain with highest residue overlap
        loc_map = {a["res_seq"]: np.array(a["xyz"]) for a in rec_ca}
        opm_by_chain: dict[str, dict[int, Any]] = {}
        for a in opm_atoms:
            if a["record"] == "ATOM" and a["atom_name"] == "CA":
                opm_by_chain.setdefault(a["chain"], {})[a["res_seq"]] = np.array(a["xyz"])

        best_chain = None
        best_keys: list[int] = []
        if receptor_chain in opm_by_chain:
            best_chain = receptor_chain
            best_keys = sorted(set(loc_map) & set(opm_by_chain[receptor_chain]))
        for ch, cmap in opm_by_chain.items():
            ov = sorted(set(loc_map) & set(cmap))
            if len(ov) > len(best_keys):
                best_chain = ch
                best_keys = ov

        if best_chain is not None and len(best_keys) >= 20:
            P = np.array([loc_map[k] for k in best_keys])
            Q = np.array([opm_by_chain[best_chain][k] for k in best_keys])
            R, p_mean, q_mean, rmsd = _kabsch_rotation(P, Q)
            if rmsd <= 5.0 or mode == "opm":
                return _write_transformed_pdb(
                    lines=lines,
                    atoms=atoms,
                    receptor_chain=receptor_chain,
                    R=R,
                    p_origin=p_mean,
                    q_target=q_mean,
                    out_pdb=out_pdb,
                    method="opm_kabsch",
                    matched_ca=len(best_keys),
                    kabsch_rmsd=round(rmsd, 4),
                    opm_half=opm_half,
                )

    # Offline fallback: align transmembrane receptor principal axis (PC1) to Z and center hydrophobic belt at Z=0
    rec_xyz = np.array([a["xyz"] for a in atoms if a["record"] == "ATOM" and a["chain"] == receptor_chain])
    origin = rec_xyz.mean(axis=0)
    _u, _s, vt = np.linalg.svd(rec_xyz - origin, full_matrices=False)
    axis = vt[0] / np.linalg.norm(vt[0])

    # Ensure extracellular/ligand side points toward +Z if a secondary peptide/ligand chain exists
    other_xyz = [a["xyz"] for a in atoms if a["chain"] != receptor_chain]
    if other_xyz:
        vec_to_lig = np.array(other_xyz).mean(axis=0) - origin
        if float(np.dot(axis, vec_to_lig)) < 0:
            axis = -axis
    elif axis[2] < 0:
        axis = -axis

    z_hat = np.array([0.0, 0.0, 1.0])
    v = np.cross(axis, z_hat)
    c = float(np.clip(np.dot(axis, z_hat), -1.0, 1.0))
    s_norm = float(np.linalg.norm(v))
    if s_norm < 1e-8:
        R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        vx = np.array(
            [
                [0.0, -v[2], v[1]],
                [v[2], 0.0, -v[0]],
                [-v[1], v[0], 0.0],
            ]
        )
        R = np.eye(3) + vx + (vx @ vx) * ((1.0 - c) / (s_norm ** 2))

    # Shift XY centroid to (0, 0) and transmembrane hydrophobic belt median Z to 0.0
    ca_rot = (np.array([a["xyz"] for a in rec_ca]) - origin) @ R.T
    hyd_mask = [a["res_name"] in HYDROPHOBIC_RESIDUES for a in rec_ca]
    hyd_z = ca_rot[hyd_mask, 2] if any(hyd_mask) else ca_rot[:, 2]
    # Trim extreme soluble loops outside +/- 25 A from initial median to refine TM hydrophobic core center
    z0 = float(np.median(hyd_z))
    core_z = hyd_z[np.abs(hyd_z - z0) <= 22.0]
    z_center = float(np.median(core_z)) if len(core_z) >= 10 else z0
    target_shift = np.array([0.0, 0.0, -z_center])

    return _write_transformed_pdb(
        lines=lines,
        atoms=atoms,
        receptor_chain=receptor_chain,
        R=R,
        p_origin=origin,
        q_target=target_shift,
        out_pdb=out_pdb,
        method="principal_axis",
        matched_ca=len(rec_ca),
        kabsch_rmsd=None,
        opm_half=None,
    )


def _write_transformed_pdb(
    *,
    lines: list[str],
    atoms: list[dict[str, Any]],
    receptor_chain: str,
    R,
    p_origin,
    q_target,
    out_pdb: str | Path,
    method: str,
    matched_ca: int,
    kabsch_rmsd: float | None,
    opm_half: float | None,
) -> OrientationSummary:
    import numpy as np

    atom_by_line = {a["line_idx"]: a for a in atoms}
    new_lines: list[str] = [
        f"REMARK 900 DRUGGABILITY MEMBRANE ORIENTATION METHOD={method} CHAIN={receptor_chain}"
    ]
    rec_ca_z: list[float] = []
    hyd_ca_z: list[float] = []

    for idx, line in enumerate(lines):
        if idx in atom_by_line:
            a = atom_by_line[idx]
            xyz = np.array(a["xyz"])
            new_xyz = (xyz - p_origin) @ R.T + q_target
            nx, ny, nz = float(new_xyz[0]), float(new_xyz[1]), float(new_xyz[2])
            new_line = f"{line[:30]}{nx:8.3f}{ny:8.3f}{nz:8.3f}{line[54:]}"
            new_lines.append(new_line)
            if a["record"] == "ATOM" and a["chain"] == receptor_chain and a["atom_name"] == "CA":
                rec_ca_z.append(nz)
                if a["res_name"] in HYDROPHOBIC_RESIDUES:
                    hyd_ca_z.append(nz)
        elif not line.startswith("CRYST1"):
            new_lines.append(line)

    Path(out_pdb).write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    hyd_list = hyd_ca_z or rec_ca_z
    return OrientationSummary(
        method=method,
        receptor_chain=receptor_chain,
        matched_ca_atoms=matched_ca,
        kabsch_rmsd_angstrom=kabsch_rmsd,
        receptor_z_min_angstrom=round(float(min(rec_ca_z)), 2),
        receptor_z_max_angstrom=round(float(max(rec_ca_z)), 2),
        hydrophobic_band_z_center_angstrom=round(float(np.median(hyd_list)), 2),
        opm_half_thickness_angstrom=opm_half,
    )


# ── Marjorie Slurm sbatch helper ──


def render_membrane_sbatch(
    complex_pdb: str,
    out_dir: str,
    *,
    job_name: str = "membrane_md",
    lipid_type: str = "POPC",
    equil_ps: float = 50.0,
    length_ns: float = 0.5,
    n_snapshots: int = 10,
    padding_nm: float = 0.9,
    orientation: str = "auto",
    opm_pdb_id: str | None = None,
    ligand_sdf: str | None = None,
    partition: str = "gpu",
    hours: float = 0.5,
    workdir: str = marjorie.DEFAULT_WORKDIR,
) -> tuple[str, marjorie.CostEstimate]:
    """Render a ready-to-submit Marjorie GPU `.sbatch` script and its `nnjr` cost estimate."""
    if lipid_type not in SUPPORTED_LIPIDS:
        raise ValueError(f"Unsupported lipid_type {lipid_type!r}; choose from {SUPPORTED_LIPIDS}")

    est = marjorie.estimate_cost(partition=partition, hours=hours)
    cmd_parts = [
        f'{workdir.rstrip("/")}/.venv/bin/druggability membrane-md',
        f'--complex "{complex_pdb}"',
        f'--out-dir "{out_dir}"',
        f"--lipid {lipid_type}",
        f"--equil-ps {equil_ps}",
        f"--length-ns {length_ns}",
        f"--n-snapshots {n_snapshots}",
        f"--padding-nm {padding_nm}",
        f"--orient {orientation}",
        "--json",
    ]
    if opm_pdb_id:
        cmd_parts.append(f"--opm-pdb-id {opm_pdb_id}")
    if ligand_sdf:
        cmd_parts.append(f'--ligand-sdf "{ligand_sdf}"')

    sbatch_text = marjorie.render_sbatch(
        job_name=job_name,
        command=" \\\n  ".join(cmd_parts),
        partition=partition,
        hours=hours,
        workdir=workdir,
    )
    return sbatch_text, est


# ── Main execution entry point ──


def run_membrane_md(
    complex_pdb: str | Path,
    *,
    lipid_type: str = "POPC",
    orientation: str = "auto",
    opm_pdb_id: str | None = None,
    opm_pdb_path: str | Path | None = None,
    ligand_sdf: str | Path | None = None,
    receptor_chain: str | None = None,
    binder_chain: str | None = None,
    padding_nm: float = 0.9,
    ionic_strength_m: float = 0.15,
    equil_ps: float = 50.0,
    length_ns: float = 0.5,
    n_snapshots: int = 10,
    dt_fs: float = 2.0,
    gpu_id: int = 0,
    precision: str = "mixed",
    out_dir: str | Path | None = None,
    timeout: int = 14400,
    openmm_python: str | Path | None = None,
) -> MembraneMDResult:
    """
    Orient a transmembrane complex, embed in an explicit phospholipid bilayer (`POPC`/`POPE`/...),
    run restrained membrane equilibration + unrestrained `MonteCarloMembraneBarostat` NPT MD,
    and compute structural stability + ensemble interface MM/GBSA metrics.
    """
    t_start = time.time()
    pdb_path = Path(complex_pdb).resolve()
    if lipid_type not in SUPPORTED_LIPIDS:
        raise ValueError(f"Unsupported lipid_type {lipid_type!r}. Supported: {SUPPORTED_LIPIDS}")
    if not pdb_path.exists():
        return MembraneMDResult(
            ok=False,
            complex_name=pdb_path.stem,
            lipid_type=lipid_type,
            orientation_method=orientation,
            receptor_chain=receptor_chain or "",
            binder_chain=binder_chain,
            total_atoms=0,
            n_lipids=0,
            n_waters=0,
            equil_ps=equil_ps,
            length_ns=length_ns,
            n_snapshots=n_snapshots,
            error=f"Complex PDB not found: {pdb_path}",
        )

    py_bin = resolve_openmm_python(openmm_python)
    if not py_bin.exists():
        return MembraneMDResult(
            ok=False,
            complex_name=pdb_path.stem,
            lipid_type=lipid_type,
            orientation_method=orientation,
            receptor_chain=receptor_chain or "",
            binder_chain=binder_chain,
            total_atoms=0,
            n_lipids=0,
            n_waters=0,
            equil_ps=equil_ps,
            length_ns=length_ns,
            n_snapshots=n_snapshots,
            error=f"OpenMM Python interpreter not found: {py_bin}",
        )

    work_dir = Path(out_dir).resolve() if out_dir else Path(tempfile.mkdtemp(prefix="membrane_md_"))
    work_dir.mkdir(parents=True, exist_ok=True)

    oriented_pdb = work_dir / "oriented_complex.pdb"
    try:
        orient_info = orient_pdb_in_membrane(
            pdb_path,
            oriented_pdb,
            receptor_chain=receptor_chain,
            mode=orientation,
            opm_pdb_id=opm_pdb_id,
            opm_pdb_path=opm_pdb_path,
        )
    except Exception as exc:
        return MembraneMDResult(
            ok=False,
            complex_name=pdb_path.stem,
            lipid_type=lipid_type,
            orientation_method=orientation,
            receptor_chain=receptor_chain or "",
            binder_chain=binder_chain,
            total_atoms=0,
            n_lipids=0,
            n_waters=0,
            equil_ps=equil_ps,
            length_ns=length_ns,
            n_snapshots=n_snapshots,
            error=f"Membrane orientation failed: {exc}",
            elapsed_seconds=round(time.time() - t_start, 2),
        )

    (work_dir / "orientation_metadata.json").write_text(
        json.dumps(orient_info.to_dict(), indent=2), encoding="utf-8"
    )

    out_json = work_dir / "membrane_md_results.json"
    worker_script = DEFAULT_WORKER_SCRIPT.resolve()

    sub_env = os.environ.copy()
    sub_env.pop("PYTHONPATH", None)
    sub_env.pop("PYTHONHOME", None)
    sub_env["VIRTUAL_ENV"] = str(py_bin.parent.parent)
    sub_env["PATH"] = f"{py_bin.parent}:{sub_env.get('PATH', '')}"

    cmd = [
        str(py_bin),
        str(worker_script),
        "--oriented-pdb",
        str(oriented_pdb),
        "--complex-name",
        pdb_path.stem,
        "--orientation-method",
        orient_info.method,
        "--out-dir",
        str(work_dir),
        "--output-json",
        str(out_json),
        "--lipid-type",
        lipid_type,
        "--padding-nm",
        str(padding_nm),
        "--ionic-strength-m",
        str(ionic_strength_m),
        "--equil-ps",
        str(equil_ps),
        "--length-ns",
        str(length_ns),
        "--n-snapshots",
        str(n_snapshots),
        "--dt-fs",
        str(dt_fs),
        "--gpu-id",
        str(gpu_id),
        "--precision",
        precision,
        "--rec-chain",
        orient_info.receptor_chain,
    ]
    if binder_chain:
        cmd.extend(["--binder-chain", str(binder_chain)])
    if ligand_sdf:
        cmd.extend(["--ligand-sdf", str(Path(ligand_sdf).resolve())])

    logger.info(
        "Launching Membrane MD worker (%s bilayer, equil=%.0f ps, prod=%.3f ns) via %s...",
        lipid_type,
        equil_ps,
        length_ns,
        py_bin,
    )
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=False,
        env=sub_env,
    )

    if proc.returncode != 0 or not out_json.exists():
        err_msg = proc.stderr.strip() or proc.stdout.strip() or f"Worker exited with {proc.returncode}"
        logger.error("Membrane MD worker failed: %s", err_msg)
        return MembraneMDResult(
            ok=False,
            complex_name=pdb_path.stem,
            lipid_type=lipid_type,
            orientation_method=orient_info.method,
            receptor_chain=orient_info.receptor_chain,
            binder_chain=binder_chain,
            total_atoms=0,
            n_lipids=0,
            n_waters=0,
            equil_ps=equil_ps,
            length_ns=length_ns,
            n_snapshots=n_snapshots,
            oriented_pdb=str(oriented_pdb),
            error=err_msg[-1500:],
            elapsed_seconds=round(time.time() - t_start, 2),
        )

    data = json.loads(out_json.read_text(encoding="utf-8"))
    data["elapsed_seconds"] = round(time.time() - t_start, 2)
    return MembraneMDResult(**data)
