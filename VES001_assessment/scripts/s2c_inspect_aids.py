"""Inspect PubChem AID descriptions for 2202295, 2202264, 2202265."""
import json
import requests

for aid in [2202295, 2202264, 2202265]:
    r = requests.get(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/assay/aid/{aid}/description/JSON", timeout=20)
    d = r.json()
    ad = d["PC_AssayContainer"][0]["assay"]["descr"]
    print(f"=== AID {aid} ===")
    print("Name:", ad.get("name"))
    print("Source:", ad.get("aid_source"))
    print("Desc:", " ".join(ad.get("description", []))[:600])
    print("Protocol:", " ".join(ad.get("protocol", []))[:400])
    print("Targets:", ad.get("target"))
    print()
