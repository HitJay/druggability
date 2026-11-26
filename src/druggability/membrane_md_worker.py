#!/usr/bin/env python3
"""
Internal OpenMM GPU worker for Explicit Phospholipid Bilayer MD (`druggability.membrane_md`).

Protocol:
  1. Repair protein/peptide complex with PDBFixer (capping long missing loops > 8 residues
     so cytosolic/extracellular unordered tails do not bloat the membrane XY patch).
  2. Optionally merge a small-molecule ligand (`--ligand-sdf`) parameterized via OpenFF 2.1.0.
  3. Embed the Z-oriented complex into an explicit lipid bilayer (`POPC`/`POPE`/...) + TIP3P-FB
     water + 0.15 M NaCl via `Modeller.addMembrane` on CUDA (falling back to CPU if no GPU).
  4. Apply `MonteCarloMembraneBarostat` (1 bar, 310 K, zero surface tension, XYIsotropic, ZFree).
  5. Stage 1: Energy minimization + restrained-solute membrane equilibration (`--equil-ps`,
     k = 5.0 kcal/mol/A^2 on protein/ligand heavy atoms) to melt lipid tails around TM helices.
  6. Stage 2: Unrestrained all-atom NPT production (`--length-ns`), recording DCD snapshots,
     bilayer P-P thickness, receptor TM backbone RMSD, binder RMSD, and optional GBn2 MM/GBSA.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import time
from pathlib import Path

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
logger = logging.getLogger("membrane_md_worker")

LIPID_RESNAMES = {"POP", "POPC", "POPE", "DOP", "DOPC", "DMP", "DMPC", "DPP", "DPPC", "DLP", "DLPC", "DLPE", "PA", "PC", "OL", "PE"}
ION_RESNAMES = {"NA", "CL", "Na+", "Cl-", "K", "K+", "MG", "CA"}
WATER_RESNAMES = {"HOH", "WAT", "SOL", "TIP3"}


def parse_args():
    p = argparse.ArgumentParser(description="Explicit Lipid Bilayer OpenMM Worker")
    p.add_argument("--oriented-pdb", required=True)
    p.add_argument("--complex-name", required=True)
    p.add_argument("--orientation-method", default="auto")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--output-json", required=True)
    p.add_argument("--lipid-type", default="POPC")
    p.add_argument("--padding-nm", type=float, default=0.9)
    p.add_argument("--ionic-strength-m", type=float, default=0.15)
    p.add_argument("--equil-ps", type=float, default=50.0)
    p.add_argument("--length-ns", type=float, default=0.5)
    p.add_argument("--n-snapshots", type=int, default=10)
    p.add_argument("--dt-fs", type=float, default=2.0)
    p.add_argument("--gpu-id", type=int, default=0)
    p.add_argument("--precision", default="mixed", choices=["single", "mixed", "double"])
    p.add_argument("--rec-chain", required=True)
    p.add_argument("--binder-chain", default=None)
    p.add_argument("--ligand-sdf", default=None)
    return p.parse_args()


def select_best_platform(mm, gpu_id: int, precision: str):
    names = [mm.Platform.getPlatform(i).getName() for i in range(mm.Platform.getNumPlatforms())]
    if "CUDA" in names:
        plat = mm.Platform.getPlatformByName("CUDA")
        props = {"DeviceIndex": str(gpu_id), "Precision": precision}
        logger.info("Using OpenMM CUDA platform (gpu=%d, precision=%s).", gpu_id, precision)
        return plat, props
    if "OpenCL" in names:
        plat = mm.Platform.getPlatformByName("OpenCL")
        props = {"Precision": precision}
        logger.info("Using OpenMM OpenCL platform.")
        return plat, props
    plat = mm.Platform.getPlatformByName("CPU")
    logger.warning("No GPU platform detected; falling back to CPU.")
    return plat, {}


def compute_frame_energy_kcal(sim, positions_nm):
    import openmm as mm
    import openmm.unit as unit

    vecs = [mm.Vec3(float(c[0]), float(c[1]), float(c[2])) * unit.nanometers for c in positions_nm]
    sim.context.setPositions(vecs)
    st = sim.context.getState(getEnergy=True)
    return float(st.getPotentialEnergy().value_in_unit(unit.kilocalories_per_mole))


def main():
    t0 = time.time()
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = Path(args.output_json).resolve()

    import mdtraj as md
    import numpy as np
    import openmm as mm
    import openmm.app as app
    import openmm.unit as unit
    import pdbfixer

    # 1. PDBFixer preparation (drop long missing loops > 8 aa so membrane patch stays compact)
    logger.info("Preparing oriented receptor/complex with PDBFixer: %s", args.oriented_pdb)
    fixer = pdbfixer.PDBFixer(filename=str(args.oriented_pdb))
    fixer.findMissingResidues()
    for key in list(fixer.missingResidues.keys()):
        if len(fixer.missingResidues[key]) > 8:
            del fixer.missingResidues[key]
    fixer.findNonstandardResidues()
    fixer.replaceNonstandardResidues()
    fixer.removeHeterogens(keepWater=False)
    fixer.findMissingAtoms()
    fixer.addMissingAtoms()
    fixer.addMissingHydrogens(7.4)

    prepared_pdb = out_dir / "prepared_solute.pdb"
    with open(prepared_pdb, "w") as fh:
        app.PDBFile.writeFile(fixer.topology, fixer.positions, fh)

    solute_pdb = app.PDBFile(str(prepared_pdb))
    modeller = app.Modeller(solute_pdb.topology, solute_pdb.positions)

    # Optional small-molecule SDF fusion via OpenFF
    off_ligand = None
    if args.ligand_sdf:
        from openff.toolkit import Molecule
        from rdkit import Chem

        rdmol = Chem.SDMolSupplier(str(args.ligand_sdf), removeHs=False)[0]
        if rdmol is None:
            raise RuntimeError(f"Failed to read molecule from {args.ligand_sdf}")
        rdmol = Chem.AddHs(rdmol, addCoords=True)
        off_ligand = Molecule.from_rdkit(rdmol, allow_undefined_stereo=True, hydrogens_are_explicit=True)
        lig_top = off_ligand.to_topology().to_openmm()
        conf_A = off_ligand.conformers[0].m_as("angstrom")
        lig_pos = [mm.Vec3(float(x), float(y), float(z)) * 0.1 for x, y, z in conf_A] * unit.nanometers
        modeller.add(lig_top, lig_pos)
        logger.info("Added small-molecule ligand from SDF (%d atoms).", off_ligand.n_atoms)

    # Record pre-membrane solute heavy atom indices for Stage-1 membrane relaxation restraints
    n_solute_atoms = modeller.topology.getNumAtoms()

    platform, plat_props = select_best_platform(mm, args.gpu_id, args.precision)

    # 2. Construct ForceField & Explicit Lipid Bilayer + Water + 0.15 M NaCl
    ff_files = ["amber14-all.xml", "amber14/tip3pfb.xml"]
    if off_ligand is not None:
        from openmmforcefields.generators import SMIRNOFFTemplateGenerator

        ff = app.ForceField(*ff_files)
        smirnoff = SMIRNOFFTemplateGenerator(molecules=[off_ligand], forcefield="openff-2.1.0")
        ff.registerTemplateGenerator(smirnoff.generator)
    else:
        ff = app.ForceField(*ff_files)

    logger.info(
        "Embedding complex into explicit %s bilayer (padding=%.2f nm, NaCl=%.2f M)...",
        args.lipid_type,
        args.padding_nm,
        args.ionic_strength_m,
    )
    modeller.addMembrane(
        ff,
        lipidType=args.lipid_type,
        membraneCenterZ=0.0 * unit.nanometer,
        minimumPadding=args.padding_nm * unit.nanometer,
        ionicStrength=args.ionic_strength_m * unit.molar,
        neutralize=True,
        platform=platform,
    )

    membrane_pdb = out_dir / "membrane_system.pdb"
    with open(membrane_pdb, "w") as fh:
        app.PDBFile.writeFile(modeller.topology, modeller.positions, fh)

    total_atoms = modeller.topology.getNumAtoms()
    n_lipids = 0
    n_waters = 0
    phosphorus_indices: list[int] = []
    for res in modeller.topology.residues():
        rname = res.name.upper()
        if rname in WATER_RESNAMES:
            n_waters += 1
        elif rname in LIPID_RESNAMES:
            p_atoms = [a.index for a in res.atoms() if a.element is not None and a.element.symbol == "P"]
            if p_atoms:
                n_lipids += 1
                phosphorus_indices.extend(p_atoms)

    logger.info(
        "Membrane system ready: %d total atoms (%d %s lipids, %d waters).",
        total_atoms,
        n_lipids,
        args.lipid_type,
        n_waters,
    )

    # 3. Build System with PME + HBond constraints + MonteCarloMembraneBarostat (zero surface tension)
    system = ff.createSystem(
        modeller.topology,
        nonbondedMethod=app.PME,
        nonbondedCutoff=1.0 * unit.nanometer,
        constraints=app.HBonds,
    )

    # Restrain solute heavy atoms during Stage 1 membrane-tail equilibration, then set k_mem_eq = 0 for Stage 2
    k_restraint = 5.0 * unit.kilocalories_per_mole / (unit.angstroms ** 2)
    restraint = mm.CustomExternalForce("0.5*k_mem_eq*periodicdistance(x, y, z, x0, y0, z0)^2")
    restraint.addGlobalParameter("k_mem_eq", k_restraint)
    restraint.addPerParticleParameter("x0")
    restraint.addPerParticleParameter("y0")
    restraint.addPerParticleParameter("z0")

    pos_init_nm = modeller.positions.value_in_unit(unit.nanometers)
    for atom in modeller.topology.atoms():
        if atom.index < n_solute_atoms and atom.element is not None and atom.element.symbol != "H":
            p0 = pos_init_nm[atom.index]
            restraint.addParticle(atom.index, [p0[0], p0[1], p0[2]])
    system.addForce(restraint)

    barostat = mm.MonteCarloMembraneBarostat(
        1.0 * unit.bar,
        0.0 * unit.bar * unit.nanometer,  # zero surface tension (NgammaT = tensionless physiological bilayer)
        310.0 * unit.kelvin,
        mm.MonteCarloMembraneBarostat.XYIsotropic,
        mm.MonteCarloMembraneBarostat.ZFree,
        25,
    )
    system.addForce(barostat)

    dt = args.dt_fs * 0.001 * unit.picoseconds
    integrator = mm.LangevinMiddleIntegrator(310.0 * unit.kelvin, 1.0 / unit.picosecond, dt)
    sim = app.Simulation(modeller.topology, system, integrator, platform, plat_props)
    sim.context.setPositions(modeller.positions)

    # 4. Energy minimization + Stage 1 restrained membrane equilibration
    logger.info("Minimizing membrane-embedded system...")
    sim.minimizeEnergy(maxIterations=1500)
    sim.context.setVelocitiesToTemperature(310.0 * unit.kelvin, 42)

    equil_steps = max(500, int(round((args.equil_ps * 1000.0) / args.dt_fs)))
    logger.info("Stage 1 — Restrained solute / lipid-tail melt (%d steps, %.1f ps)...", equil_steps, args.equil_ps)
    sim.step(equil_steps)

    # 5. Stage 2 — Unrestrained all-atom membrane NPT production
    sim.context.setParameter("k_mem_eq", 0.0)
    prod_steps = max(1000, int(round((args.length_ns * 1_000_000.0) / args.dt_fs)))
    save_interval = max(50, prod_steps // max(1, args.n_snapshots))

    dcd_path = out_dir / "production.dcd"
    sim_log = out_dir / "simulation.log"
    sim.reporters.append(app.DCDReporter(str(dcd_path), save_interval))
    sim.reporters.append(
        app.StateDataReporter(
            str(sim_log),
            save_interval,
            step=True,
            potentialEnergy=True,
            temperature=True,
            volume=True,
            speed=True,
            progress=True,
            totalSteps=equil_steps + prod_steps,
        )
    )

    logger.info("Stage 2 — Unrestrained membrane NPT production (%d steps, %.3f ns)...", prod_steps, args.length_ns)
    t_prod = time.time()
    sim.step(prod_steps)
    prod_wall = time.time() - t_prod
    ns_per_day = float(args.length_ns / (prod_wall / 86400.0)) if prod_wall > 0 else 0.0
    logger.info("Production complete in %.1f s (%.1f ns/day).", prod_wall, ns_per_day)

    # 6. Trajectory post-processing: Bilayer P-P thickness, Receptor/Binder RMSD & Ensemble MM/GBSA
    traj = md.load(str(dcd_path), top=str(membrane_pdb))
    top = traj.topology
    n_frames = traj.n_frames

    # Bilayer thickness from upper vs lower leaflet phosphorus Z separation
    thickness_per_frame: list[float] = []
    if len(phosphorus_indices) >= 4:
        p_idx = np.array(phosphorus_indices, dtype=int)
        for f_i in range(n_frames):
            pz_ang = traj.xyz[f_i, p_idx, 2] * 10.0
            z_mid = float(np.median(pz_ang))
            upper = pz_ang[pz_ang > z_mid]
            lower = pz_ang[pz_ang <= z_mid]
            if len(upper) > 0 and len(lower) > 0:
                thickness_per_frame.append(float(np.mean(upper) - np.mean(lower)))
    bilayer_mean = round(float(np.mean(thickness_per_frame)), 2) if thickness_per_frame else 0.0
    bilayer_std = round(float(np.std(thickness_per_frame)), 2) if thickness_per_frame else 0.0

    # Identify solute chains (inside initial n_solute_atoms)
    solute_chains = []
    for ch in top.chains:
        ch_atoms = [a.index for a in ch.atoms if a.index < n_solute_atoms]
        if ch_atoms:
            solute_chains.append((ch, ch_atoms))

    rec_chain_obj, rec_atoms = solute_chains[0]
    for ch, ch_atoms in solute_chains:
        if ch.chain_id == args.rec_chain:
            rec_chain_obj, rec_atoms = ch, ch_atoms
            break

    binder_chain_id: str | None = None
    binder_atoms: list[int] = []
    for ch, ch_atoms in solute_chains:
        if ch.index == rec_chain_obj.index:
            continue
        if args.binder_chain and ch.chain_id != args.binder_chain:
            continue
        binder_chain_id = ch.chain_id or f"chain{ch.index}"
        binder_atoms = ch_atoms
        break

    rec_traj = traj.atom_slice(rec_atoms)
    rec_bb = rec_traj.topology.select("backbone")
    if len(rec_bb) == 0:
        rec_bb = rec_traj.topology.select("name CA")
    rec_rmsd_A = (md.rmsd(rec_traj, rec_traj, 0, atom_indices=rec_bb) * 10.0).tolist() if len(rec_bb) > 0 else [0.0]

    mean_binder_rmsd: float | None = None
    final_binder_rmsd: float | None = None
    mean_dg: float | None = None
    std_dg: float | None = None
    delta_gs: list[float] = []

    if binder_atoms:
        rec_arr = np.array(rec_atoms, dtype=int)
        bnd_arr = np.array(binder_atoms, dtype=int)
        comp_arr = np.concatenate([rec_arr, bnd_arr])
        comp_traj = traj.atom_slice(comp_arr)
        bnd_traj = traj.atom_slice(bnd_arr)

        # Minimum-image PBC re-centering of binder relative to receptor COM
        n_rec = len(rec_arr)
        for f_i in range(n_frames):
            box = traj.unitcell_lengths[f_i]
            com_r = comp_traj.xyz[f_i, :n_rec].mean(axis=0)
            com_b = comp_traj.xyz[f_i, n_rec:].mean(axis=0)
            shift = np.round((com_b - com_r) / box) * box
            comp_traj.xyz[f_i, n_rec:] -= shift
            bnd_traj.xyz[f_i] -= shift

        # Superpose complex on receptor backbone to measure binder pocket-drift/conformational RMSD
        comp_rec_bb = comp_traj.topology.select(f"index < {n_rec} and backbone")
        if len(comp_rec_bb) > 0:
            comp_traj.superpose(comp_traj, 0, atom_indices=comp_rec_bb)
        bnd_heavy_in_comp = [
            i for i in range(n_rec, comp_traj.n_atoms)
            if comp_traj.topology.atom(i).element is not None and comp_traj.topology.atom(i).element.symbol != "H"
        ]
        if bnd_heavy_in_comp:
            ref_xyz = comp_traj.xyz[0, bnd_heavy_in_comp]
            rmsd_vals = np.sqrt(np.mean(np.sum((comp_traj.xyz[:, bnd_heavy_in_comp] - ref_xyz) ** 2, axis=-1), axis=-1)) * 10.0
            mean_binder_rmsd = round(float(np.mean(rmsd_vals)), 2)
            final_binder_rmsd = round(float(rmsd_vals[-1]), 2)

        # Implicit GBn2 interface binding energy on standard protein/peptide complexes
        if off_ligand is None:
            try:
                tmp_c = out_dir / "_tmp_comp.pdb"
                tmp_r = out_dir / "_tmp_rec.pdb"
                tmp_b = out_dir / "_tmp_bnd.pdb"
                comp_traj[0].save_pdb(str(tmp_c))
                rec_traj[0].save_pdb(str(tmp_r))
                bnd_traj[0].save_pdb(str(tmp_b))

                ff_gb = app.ForceField("amber14-all.xml", "implicit/gbn2.xml")
                pc, pr, pb = app.PDBFile(str(tmp_c)), app.PDBFile(str(tmp_r)), app.PDBFile(str(tmp_b))
                sc = ff_gb.createSystem(pc.topology, nonbondedMethod=app.NoCutoff, constraints=None)
                sr = ff_gb.createSystem(pr.topology, nonbondedMethod=app.NoCutoff, constraints=None)
                sb = ff_gb.createSystem(pb.topology, nonbondedMethod=app.NoCutoff, constraints=None)

                cpu_plat = mm.Platform.getPlatformByName("CPU")
                sim_c = app.Simulation(pc.topology, sc, mm.VerletIntegrator(0.001), cpu_plat)
                sim_r = app.Simulation(pr.topology, sr, mm.VerletIntegrator(0.001), cpu_plat)
                sim_b = app.Simulation(pb.topology, sb, mm.VerletIntegrator(0.001), cpu_plat)

                snap_idx = np.linspace(0, n_frames - 1, min(args.n_snapshots, n_frames), dtype=int)
                for fi in snap_idx:
                    ec = compute_frame_energy_kcal(sim_c, comp_traj.xyz[fi])
                    er = compute_frame_energy_kcal(sim_r, rec_traj.xyz[fi])
                    eb = compute_frame_energy_kcal(sim_b, bnd_traj.xyz[fi])
                    delta_gs.append(round(ec - (er + eb), 2))

                mean_dg = round(float(np.mean(delta_gs)), 2)
                std_dg = round(float(np.std(delta_gs)), 2)
                for tp in (tmp_c, tmp_r, tmp_b):
                    if tp.exists():
                        tp.unlink()
            except Exception as exc:
                logger.warning("Optional GBn2 snapshot evaluation skipped: %s", exc)

    payload = {
        "ok": True,
        "complex_name": args.complex_name,
        "lipid_type": args.lipid_type,
        "orientation_method": args.orientation_method,
        "receptor_chain": rec_chain_obj.chain_id or args.rec_chain,
        "binder_chain": binder_chain_id,
        "total_atoms": total_atoms,
        "n_lipids": n_lipids,
        "n_waters": n_waters,
        "equil_ps": args.equil_ps,
        "length_ns": args.length_ns,
        "n_snapshots": n_frames,
        "mean_rec_rmsd": round(float(np.mean(rec_rmsd_A)), 2),
        "final_rec_rmsd": round(float(rec_rmsd_A[-1]), 2),
        "mean_binder_rmsd": mean_binder_rmsd,
        "final_binder_rmsd": final_binder_rmsd,
        "bilayer_thickness_mean_angstrom": bilayer_mean,
        "bilayer_thickness_std_angstrom": bilayer_std,
        "mean_delta_g": mean_dg,
        "std_delta_g": std_dg,
        "delta_g_trajectory": delta_gs,
        "ns_per_day": round(ns_per_day, 1),
        "oriented_pdb": str(Path(args.oriented_pdb).resolve()),
        "membrane_system_pdb": str(membrane_pdb),
        "production_dcd": str(dcd_path),
        "simulation_log": str(sim_log),
        "result_json": str(out_json),
        "elapsed_seconds": round(time.time() - t0, 2),
        "error": None,
    }
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    logger.info("Saved membrane MD results to %s", out_json)


if __name__ == "__main__":
    main()
