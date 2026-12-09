"""Run the pipeline over every pair of a Dataset (one pair = a dataset of size 1).

Layout: <out>/<pair_id>/{run.json, R1_source/, R2_candidate/, L_align/, V_verify/, m1.json, trace.json}
Re-running with the same <out> resumes; finished pairs are skipped.
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path

from .adapter import PendingCall
from .dataset import Dataset
from .driver import run as run_one


def _seed(pair_id: str) -> int:
    return zlib.crc32(pair_id.encode()) % 100000  # stable control sampling per pair


def run_dataset(ds: Dataset, out: Path, backend: str, log=print) -> dict:
    out = Path(out).resolve()
    done, pending, failed = [], [], []
    for pair in ds.pairs:
        run_dir = out / pair.pair_id
        cfg = {"src_images": list(pair.src), "cand_images": list(pair.cand), "seed": _seed(pair.pair_id)}
        path = run_dir / "run.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            if (saved["src_images"], saved["cand_images"]) != (cfg["src_images"], cfg["cand_images"]):
                raise ValueError(f"{run_dir} holds different inputs; use a fresh --out")
        else:
            run_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        if (run_dir / "m1.json").is_file():
            done.append(pair.pair_id)
            continue
        try:
            result = run_one(run_dir, backend)
            done.append(pair.pair_id)
            log(f"{pair.pair_id}: {result['status']}")
        except PendingCall as p:
            pending.append(pair.pair_id)
            log(f"{pair.pair_id}: PENDING {p.request_path}")
        except Exception as e:  # noqa: BLE001 - keep going, record the failure
            failed.append(pair.pair_id)
            (run_dir / "error.txt").write_text(repr(e), encoding="utf-8")
            log(f"{pair.pair_id}: ERROR {e!r}")
    summary = {"dataset": ds.name, "backend": backend, "out": str(out), "pairs": len(ds.pairs),
               "done": len(done), "pending": len(pending), "failed": failed}
    log(json.dumps(summary, ensure_ascii=False))
    return summary
