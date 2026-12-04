"""Recreate the blind copies the readers saw (byte-identical copies of forms/<form>/<variant>_p1.png).
The copies themselves are not stored; reads/key.json and reads/table_key.json map each random name to its source.
    python experiments/u2/make_blind.py
"""
import json, shutil
from pathlib import Path
B = Path(__file__).parent
for kf, d in (("reads/key.json", "blind/c"), ("reads/table_key.json", "blind/t")):
    (B / d).mkdir(parents=True, exist_ok=True)
    for n, x in json.load(open(B / kf)).items():
        shutil.copy(B / f"forms/{x['form']}/{x['variant']}_p1.png", B / d / f"{n}.png")
for s in ("pay", "ovs", "emp", "wth"):
    shutil.copy(B / f"forms/{s}/I_p1.png", B / f"blind/ref_{s}.png")
