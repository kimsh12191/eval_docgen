"""Run the repository M1 driver on one or more controlled image pairs."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent
DRIVER = DATA.parents[1] / "driver.py"


def load_pairs():
    return [json.loads(line) for line in (DATA / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]


def validate(pairs):
    hashes = json.loads((DATA / "sha256.json").read_text(encoding="utf-8"))
    paths = {path for pair in pairs for role in ("src", "cand") for path in pair[role]}
    assert len(pairs) == len({pair["pair_id"] for pair in pairs}) == 336
    assert paths == set(hashes)
    for rel in paths:
        path = DATA / rel
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[rel]:
            raise ValueError(f"PNG checksum mismatch: {path}")
    print(f"OK: {len(pairs)} pairs, {len(paths)} page images")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--check", action="store_true")
    choice.add_argument("--pair", metavar="ID")
    choice.add_argument("--all", action="store_true")
    choice.add_argument("--pair-list", type=Path, metavar="FILE",
                        help="text file with one pair ID per line (e.g. subsets/smoke.txt)")
    parser.add_argument("--backend", choices=("openai_compatible", "anthropic_api", "subagent_relay"),
                        default="subagent_relay")
    parser.add_argument("--out", type=Path, help="Run directory for this backend/model combination")
    args = parser.parse_args()
    pairs = load_pairs()
    if args.check:
        validate(pairs)
        return
    if args.pair:
        pairs = [pair for pair in pairs if pair["pair_id"] == args.pair]
        if not pairs:
            parser.error("unknown pair ID")
    if args.pair_list:
        wanted = [l.strip() for l in args.pair_list.read_text(encoding="utf-8").splitlines()
                  if l.strip() and not l.startswith("#")]
        known = {p["pair_id"] for p in pairs}
        if set(wanted) - known:
            parser.error(f"unknown pair IDs: {sorted(set(wanted) - known)}")
        pairs = [p for p in pairs if p["pair_id"] in set(wanted)]
    out = args.out or DATA / "runs" / args.backend
    pending = 0
    for pair in pairs:
        run = out.resolve() / pair["pair_id"]
        src, cand = ([str((DATA / p).resolve()) for p in pair[role]] for role in ("src", "cand"))
        config = run / "run.json"
        if config.exists():
            saved = json.loads(config.read_text(encoding="utf-8"))
            if (saved["src_images"], saved["cand_images"]) != (src, cand):
                parser.error(f"{run} already contains different input paths. Use a fresh --out directory.")
        if (run / "m1.json").is_file():
            continue
        print(pair["pair_id"], flush=True)
        subprocess.run([sys.executable, str(DRIVER), str(run), "--backend", args.backend,
                        "--src", *src, "--cand", *cand], check=True)
        if not (run / "m1.json").exists():
            pending += 1
    if pending:
        print(f"{pending} pair(s) awaiting relay responses")


if __name__ == "__main__":
    main()
