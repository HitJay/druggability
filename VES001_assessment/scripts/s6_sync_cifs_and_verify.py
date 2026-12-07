"""Copy Round-2 structure off-target deliverables to CIFS and verify sha256."""
import hashlib
import os
import shutil

LOCAL_OUT = "/das/user/QYJI/druggability/VES001_assessment/output"
CIFS_DIR = "/TDE_TV/shared_folder/QYJI/druggability/RIC-424_VES001"
FILES = [
    "ves001_structure_offtarget_report.html",
    "ves001_structure_offtarget_candidates.csv",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


for fn in FILES:
    src = os.path.join(LOCAL_OUT, fn)
    dst = os.path.join(CIFS_DIR, fn)
    shutil.copyfile(src, dst)
    h1, h2 = sha256(src), sha256(dst)
    assert h1 == h2, f"Hash mismatch for {fn}"
    print(f"OK {fn} | sha256={h1[:16]}... | bytes={os.path.getsize(dst)}")
