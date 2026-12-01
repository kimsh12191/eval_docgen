"""Reuse the legacy Chromium renderer and report its LIMITED baseline/stress audit.
No automatic visual approval: manual/independent pixel audit is required for a pass.
Run in an isolated container with no network and no sensitive filesystem mounts.
"""
import argparse
import sys
from pathlib import Path
from metrics import dump

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--template",required=True,type=Path);p.add_argument("--chromium",required=True,type=Path)
    p.add_argument("--outdir",required=True,type=Path);a=p.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"expA"/"tools"))
    from score_template import render
    from render_audit_v5 import browser_script
    from evaluate_v5 import robust
    a.outdir.mkdir(parents=True,exist_ok=True)
    res,pngs=render(a.chromium,a.template,browser_script(stress_empty=True),a.outdir,"page")
    diagnostics=robust(res)
    dump(res,a.outdir/"legacy_render.json")
    dump({"cases":[{"id":"legacy_normal","status":"fail" if diagnostics["normal_overflow_pages"] else "unknown","evidence":pngs},
                   {"id":"legacy_long_values","status":"fail" if diagnostics["broken_field_count"] or diagnostics["stress_overflow_pages"] else "unknown","evidence":["legacy_render.json"]}],
          "diagnostics":diagnostics,"note":"Legacy DOM diagnostics only; inspect actual stress raster and expected values before marking pass."},a.outdir/"audit.json")

if __name__=="__main__":main()
