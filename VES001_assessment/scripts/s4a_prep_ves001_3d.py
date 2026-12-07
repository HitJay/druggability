"""Prepare 3D ETKDGv3 + MMFF94 minimized SDF for VES-001 (zwitterion at pH 7.4 and neutral)."""
import os
from rdkit import Chem
from rdkit.Chem import AllChem

OUT_DIR = "/das/user/QYJI/druggability/VES001_assessment/data/docking"
os.makedirs(OUT_DIR, exist_ok=True)

FORMS = {
    "ves001_zwitterion": "CC(C)(C)CC[C@H]([NH2+]Cc1ccc2c(c1)COCC2)C(=O)[O-]",
    "ves001_neutral": "CC(C)(C)CC[C@H](NCc1ccc2c(c1)COCC2)C(=O)O",
}

for name, smi in FORMS.items():
    mol = Chem.MolFromSmiles(smi)
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = 42
    rc = AllChem.EmbedMolecule(mol, params)
    assert rc == 0, f"Embed failed for {name}"
    AllChem.MMFFOptimizeMolecule(mol, maxIters=500)
    sdf_path = os.path.join(OUT_DIR, f"{name}.sdf")
    w = Chem.SDWriter(sdf_path)
    w.write(mol)
    w.close()
    print(f"Wrote {sdf_path} (atoms={mol.GetNumAtoms()})")
