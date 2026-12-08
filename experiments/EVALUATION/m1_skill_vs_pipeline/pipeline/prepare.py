"""Build the blinded scratch workspace for all runs (PREREGISTRATION 2, 3, 7).

    python prepare.py <workspace_dir> [--reps 3] [--pairs P1,P2,...]

Each run gets a random id and random image names. The id -> (pair, method, rep)
key is written to ../runs/manifest.json in the repository, never into the workspace.
"""
from __future__ import annotations

import argparse
import json
import random
import secrets
import shutil
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
EVAL = EXP.parent
PACK_IMG = EVAL / "m1_gpt_v4/validation_pack/inputs/images"
INV = EVAL / "m1_validation_v2/base_20261203/candidates/commercial_invoice"
SNAP = EVAL / "m1_gpt_v4/validation_pack/skill_snapshot"


def _pack(doc):
    return sorted(str(p) for p in (PACK_IMG / doc).glob("p*.png"))


PAIRS = {
    "P1": ([str(INV / "E1/candidate.png")], [str(INV / "C0/candidate.png")]),
    "P1r": ([str(INV / "C0/candidate.png")], [str(INV / "E1/candidate.png")]),
    "P2": (_pack("D0021"), _pack("D0022")),
    "P3": (_pack("D0021"), _pack("D0040")),
    "P4": (_pack("D0030"), _pack("D0051")),
    "P5": (_pack("D0030"), _pack("D0039")),
    "P6": (_pack("D0012"), _pack("D0013")),
    "P7": (_pack("D0021"), _pack("D0028")),
    "P8": (_pack("D0001"), _pack("D0037")),
}
PAIR_INDEX = {p: i + 1 for i, p in enumerate(PAIRS)}


def _copy_imgs(paths, dst: Path):
    out = []
    for p in paths:
        q = dst / f"img_{secrets.token_hex(4)}.png"
        shutil.copyfile(p, q)
        out.append(str(q))
    return out


def build(ws: Path, reps: int, pairs: list[str], manifest_path: Path, order_seed=20261208):
    ws.mkdir(parents=True, exist_ok=True)
    runs = []
    for rep in range(1, reps + 1):
        for pair in pairs:
            methods = ["S", "P"] if (PAIR_INDEX[pair] + rep) % 2 else ["P", "S"]
            for m in methods:  # interleave S/P (prereg 8)
                rid = "r_" + secrets.token_hex(3)
                rd = ws / rid
                (rd / "img").mkdir(parents=True)
                src = _copy_imgs(PAIRS[pair][0], rd / "img")
                cand = _copy_imgs(PAIRS[pair][1], rd / "img")
                if m == "S":
                    shutil.copytree(SNAP, rd / "skill")  # unchanged text (user decision)
                cfg = {"src_images": src, "cand_images": cand, "seed": PAIR_INDEX[pair]}
                (rd / "run.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
                runs.append({"run_id": rid, "pair": pair, "method": m, "rep": rep,
                             "workspace": str(rd), "src_origin": PAIRS[pair][0],
                             "cand_origin": PAIRS[pair][1]})
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({"runs": runs}, indent=2, ensure_ascii=False), encoding="utf-8")
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--pairs", default=",".join(PAIRS))
    ap.add_argument("--manifest", type=Path, default=EXP / "runs/manifest.json")
    a = ap.parse_args()
    runs = build(a.workspace, a.reps, a.pairs.split(","), a.manifest)
    print(len(runs), "runs ->", a.manifest)


if __name__ == "__main__":
    main()
