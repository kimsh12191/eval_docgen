import argparse,json,hashlib
from pathlib import Path
from m4_grid import score_documents
from m4_geometry import score_geometry
from m4_effective import effective_score
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def score(ref,cand,damage):
 if not isinstance(damage,dict):raise ValueError('damage evidence must be an object')
 top=score_documents(ref,cand);geo=score_geometry(ref,cand)
 return {'validated':False,'topology':top,'geometry':geo,'effective':effective_score(top,geo,damage,inventory_complete=ref['complete'] and cand['complete'])}
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--candidate',required=True);p.add_argument('--damage',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 o=score(load(a.reference),load(a.candidate),load(a.damage));o['inputs']={k:hashlib.sha256(Path(getattr(a,k)).read_bytes()).hexdigest() for k in ('reference','candidate','damage')}
 out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
 print(json.dumps({k:o['effective'][k] for k in ('topology','geometry','scope')},ensure_ascii=False))
if __name__=='__main__':main()
