# M5 semantic component v2 controlled validation

29 new authored HTML/PNG fixtures in 4 groups (unsigned:16, signature:4, paired:6, counts:3). All rendered locally using WeasyPrint and PyMuPDF; fictional values and authored slot geometry, rendered text containment and explicit visual occlusion. 18/18 calculator tests and 56/56 controlled assertions passed locally. 23 eligible, 5 rejected, 1 unverified. Do not interpret as an independent VLM or generator performance test.

From repo root:
```bash
PYTHONPATH=skills/docgen-eval/scripts python experiments/m5_component_20261202/run_experiment.py
PYTHONPATH=skills/docgen-eval/scripts python experiments/m5_component_20261202/legacy_compare.py --legacy-dir skills/docgen-eval/scripts
python -m unittest discover -s tests -p test_m5_component.py -v
```
On Windows PowerShell set `$env:PYTHONPATH = "skills/docgen-eval/scripts"` first. Fixture renderer requires WeasyPrint, PyMuPDF, Pillow and an installed Korean font (Noto Sans CJK KR used); the calculator is stdlib-only. Runner recreates actual fixtures/ and JSON in this experiment directory. Re-running may yield renderer/font-dependent text-fit results; do not change metrics to force passes. Historical old comparison used earlier physical M5 from the conversation archive. Current calculator blob 0c958fc251063fd0a0387bb0872be3b75076a4e2, exact runner blob 40674380630147d9db4b1e4156b977abbeb29559, comparison runner blob 0f08a8d8d457de924dbcc34b063f469a744666da match locally executed sources. Git test import path adjusted for relocated repo.

[summary.json](summary.json) preserves observed scores (fixture pair distances rounded to 4 decimals); [spec](../../docs/m5_component_diversity.md). Actual PNGs, embedded report and full ZIP delivered through chat, not uploaded here because container-to-Git binary transfer is unavailable. User-provided screenshot deliberately not published; only abstract diagnostic scores are recorded here. Screenshot was independently manually transcribed once, nonblind; no formal eligibility. Prior source-inspired 51-fixture experiment remains preserved.

M4/M6 unchanged. New v2 standalone; v1 physical M5 and older integrated U2 M5 retained for historical comparison. No auto-approval.