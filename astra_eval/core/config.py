"""One settings file for astra.py and report.combined (--config, or the path in ASTRA_CONFIG).

{
  "ocr":    {"backend": "internal", "base_url": "http://host:port", "timeout_s": 300, ...},
  "backend": "local | openai_compatible | relay",
  "openai_compatible": {"base_url": "http://host:port/v1", "model": "...", "api_key_env": "...",
                        "timeout_s": 600, "temperature": 0, "max_tokens": 8000, "extra_body": {}},
  "review": {"metrics": ["M1","M2","M3"], "batch": 8, "max_questions": 60, "m1_candidates": 8},
  "schema": {"enabled": true}
}

Every section may be left out. Without "backend" (or with "local") no model is called: the
scores and review items are the local ones. The "backend" and "openai_compatible" keys are
the ones the html evaluator's config uses, so its server settings can be copied over as they are.
"""
import json, os
from pathlib import Path
from astra_eval.core import model, ocr

REVIEW=dict(metrics=['M1','M2','M3'],batch=8,max_questions=60,m1_candidates=8)

def load(path=None,env=os.environ):
    path=path or env.get('ASTRA_CONFIG')
    data=json.loads(Path(path).read_text(encoding='utf-8-sig')) if path else {}
    if not isinstance(data,dict):raise ValueError('The config file must hold a JSON object')
    review=dict(REVIEW,**(data.get('review') or {}))
    if not set(review['metrics'])<=set(REVIEW['metrics']):raise ValueError('review.metrics: use M1, M2, M3')
    if int(review['batch'])<1:raise ValueError('review.batch must be at least 1')
    return dict(path=str(path) if path else None,ocr=ocr.settings(data.get('ocr'),env),
                model=model.settings(data),review=review,schema=dict(dict(enabled=False),**(data.get('schema') or {})))
