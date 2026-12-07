import os

DATA_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/data"
IN_DIR = "/das/user/QYJI/druggability/LY3475766_assessment/boltz_inputs"
os.makedirs(IN_DIR, exist_ok=True)


def read_fasta(name):
    with open(os.path.join(DATA_DIR, name)) as f:
        return "".join(l.strip() for l in f if not l.startswith(">"))


hA8_full = read_fasta("ANGPTL8_HUMAN_Q6UXH0.fasta")   # 198 aa, SP 1-21
mA8_full = read_fasta("ANGPTL8_MOUSE_Q8R1L8.fasta")   # 198 aa, SP 1-21
hA3_full = read_fasta("ANGPTL3_HUMAN_Q9Y5C1.fasta")   # 460 aa, SP 1-16, CCD 17-220
lilrb2_full = read_fasta("LILRB2_HUMAN_Q8N423.fasta") # 597 aa, SP 1-21, ECD 22-460
pirb_full = read_fasta("PIRB_MOUSE_P97484.fasta")     # 841 aa, SP 1-24, ECD 25-642

hA8_mat = hA8_full[21:]       # 22-198 (177 aa)
mA8_mat = mA8_full[21:]       # 22-198 (177 aa)
hA3_ccd = hA3_full[16:220]    # 17-220 (204 aa)
lilrb2_ecd = lilrb2_full[21:460] # 22-460 (439 aa)
pirb_ecd = pirb_full[24:642]     # 25-642 (618 aa)

# LY3475766 Fab variable regions from US Patent 12,180,270 B2 (SEQ ID NO: 9 & 10)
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


write_yaml("angptl8_lilrb2.yaml", [("A", hA8_mat), ("B", lilrb2_ecd)])
write_yaml("angptl8_pirb.yaml", [("A", mA8_mat), ("B", pirb_ecd)])
write_yaml("angptl3_8_fab.yaml", [("A", hA8_mat), ("B", hA3_ccd), ("C", hA3_ccd), ("H", LY_VH), ("L", LY_VL)])
