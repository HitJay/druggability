import os

DATA_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/data"
IN_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/boltz_inputs_focused"
os.makedirs(IN_DIR, exist_ok=True)


def read_fasta(name):
    with open(os.path.join(DATA_DIR, name)) as f:
        return "".join(l.strip() for l in f if not l.startswith(">"))


hA8 = read_fasta("ANGPTL8_HUMAN_Q6UXH0.fasta")
mA8 = read_fasta("ANGPTL8_MOUSE_Q8R1L8.fasta")
hA3 = read_fasta("ANGPTL3_HUMAN_Q9Y5C1.fasta")
lilrb2 = read_fasta("LILRB2_HUMAN_Q8N423.fasta")
pirb = read_fasta("PIRB_MOUSE_P97484.fasta")

LY_VL = "DIVMTQTPLSLPVTPGEPASISCRSSQSLLDSDDGNTYLDWYLQKPGQSPQLLIYMLSYRASGVPDRFSGSGSGTDFTLKISRVEAEDVGIYYCMQRIEFPLTFGGGTKVEIK"
LY_VH = "QVTLKESGPTLVKPTQTLTLTCTFSGFSLSISGVGVGWIRQPPGKALEWLALIYRNDDKRYSPSLKSRLTITKDTSKNQVVLTLTNMDPVDTATYYCARTYSSGWYGNWFDPWGQGTLVTVSS"


def write_yaml(fname, chains):
    lines = ["version: 1", "sequences:"]
    for cid, seq in chains:
        lines.append("  - protein:")
        lines.append(f"      id: {cid}")
        lines.append(f"      sequence: {seq}")
    p = os.path.join(IN_DIR, fname)
    with open(p, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {p} (chains={len(chains)}, total_aa={sum(len(s) for _, s in chains)})")


# 1. N-terminal HDX-MS active site + LY3475766 Fab
write_yaml("a3_8_nterm_fab.yaml", [
    ("A", hA8[21:85]),    # 22-85 (64 aa)
    ("B", hA3[16:105]),   # 17-105 (89 aa)
    ("C", hA3[16:105]),   # 17-105 (89 aa)
    ("H", LY_VH),         # 123 aa
    ("L", LY_VL),         # 113 aa
])

# 2. C-terminal A130-198 (exact Li et al. 2023 construct) + LILRB2 D1-D2 (22-229)
write_yaml("a8_cterm_lilrb2_d1d2.yaml", [
    ("A", hA8[129:198]),     # 130-198 (69 aa)
    ("B", lilrb2[21:229]),   # 22-229 (208 aa)
])

# 3. C-terminal mANGPTL8 130-198 + PirB D1-D2 (25-220)
write_yaml("a8_cterm_pirb_d1d2.yaml", [
    ("A", mA8[129:198]),   # 130-198 (69 aa)
    ("B", pirb[24:220]),   # 25-220 (196 aa)
])
