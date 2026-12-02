"""Browser-free agent entry point. Standard library only. HTML is parsed, never executed."""
import argparse
import hashlib
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from metrics import load, dump, validate, score, diversity, box
from read import catalog

CHECKS = {"clipping", "overlap", "page_cutoff", "glyphs"}

class StaticHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags=Counter()
        self.fields=Counter()
        self.spans=[]
    def handle_starttag(self, tag, attrs):
        self.tags[tag]+=1
        a=dict(attrs)
        if a.get("data-field"):
            self.fields[a["data-field"]]+=1
        if tag in ("td","th") and ("rowspan" in a or "colspan" in a):
            self.spans.append({"tag":tag,"rowspan":a.get("rowspan","1"),"colspan":a.get("colspan","1")})
    handle_startendtag=handle_starttag

def static_html(path):
    p=StaticHTML()
    p.feed(Path(path).read_text(encoding="utf-8"))
    p.close()
    return {"tags":dict(p.tags),"field_occurrences":dict(p.fields),"declared_spans":p.spans,
            "scope":"static markup only; not evidence of rendered visibility, layout or semantic equivalence"}

def artifact(path):
    p=Path(path)
    if not p.is_file(): raise FileNotFoundError(p)
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return {"path":str(p.resolve()),"sha256":h.hexdigest(),"bytes":p.stat().st_size}

def check_pages(doc,n):
    for k in ("fields","tables","regions"):
        if any(x["page"]>n for x in doc[k]):
            raise ValueError("reader page exceeds supplied images: "+k)

def baseline(doc,n):
    checks=doc["checks"]
    if len(checks)!=4 or {x["id"] for x in checks}!=CHECKS:
        raise ValueError("exactly four distinct baseline checks required")
    counts=Counter()
    for x in checks:
        s=x["status"]
        if s not in ("pass","fail","unknown") or not isinstance(x["observation"],str) or not x["observation"].strip():
            raise ValueError("invalid baseline audit status/observation")
        evidence=x["evidence"]
        if not isinstance(evidence,list) or (s=="fail" and not evidence):
            raise ValueError("failure requires localized evidence")
        for e in evidence:
            if type(e["page"]) is not int or not 1<=e["page"]<=n or not box(e["bbox"]) or not e["detail"]:
                raise ValueError("invalid visual evidence")
        counts[s]+=1
    return {"status":"fail" if counts["fail"] else "unknown" if counts["unknown"] else "pass",
            "score":counts["pass"]/4 if not counts["unknown"] else None,
            "lower":counts["pass"]/4,"upper":(counts["pass"]+counts["unknown"])/4,"checks":checks,
            "scope":"four visible defect categories, not stress robustness or a field accuracy"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    cat=sub.add_parser("catalog");cat.add_argument("--reference",required=True);cat.add_argument("--output",required=True)
    a=sub.add_parser("score")
    for name in ("html","reference","candidate-read","source-id","input-id","reader-id","outdir"):
        a.add_argument("--"+name,required=True)
    a.add_argument("--source-images",nargs="+",required=True)
    a.add_argument("--generated-images",nargs="+",required=True)
    a.add_argument("--intent",choices=("reproduce","variation","expansion"),required=True)
    a.add_argument("--visual-audit");a.add_argument("--stress-audit")
    a.add_argument("--peer-read");a.add_argument("--peer-input-id")
    a.add_argument("--reference-status",choices=("provisional","adjudicated"),default="provisional")
    a.add_argument("--provenance",choices=("unverified","verified"),default="unverified")
    args=p.parse_args()
    if args.command=="catalog":
        dump(catalog(load(args.reference)),args.output);return
    source=[artifact(x) for x in args.source_images]
    generated=[artifact(x) for x in args.generated_images]
    ref=validate(load(args.reference),True);cand=validate(load(args.candidate_read))
    # Expected instance may intentionally have more pages than the original.
    if args.intent=="reproduce":check_pages(ref,len(source))
    check_pages(cand,len(generated))
    result=score(ref,cand,load(args.stress_audit) if args.stress_audit else None)
    result["baseline_visual_quality"]=baseline(load(args.visual_audit),len(generated)) if args.visual_audit else {"status":"not_run","score":None}
    result["diversity"]={"status":"no_peer","score":None}
    if args.peer_read:
        result["diversity"]=diversity(ref,cand,validate(load(args.peer_read)),args.input_id,args.peer_input_id)
        result["diversity"]["note"]="Peer render quality/provenance must be independently verified before selection."
    manifest={"source_id":args.source_id,"input_id":args.input_id,"reader_id":args.reader_id,
              "intent":args.intent,"reference_status":args.reference_status,"html_image_provenance":args.provenance,
              "source_images":source,"generated_images":generated,"html":artifact(args.html),
              "reference":artifact(args.reference),"candidate_read":artifact(args.candidate_read),
              "visual_audit":artifact(args.visual_audit) if args.visual_audit else None,
              "stress_audit":artifact(args.stress_audit) if args.stress_audit else None,
              "peer_read":artifact(args.peer_read) if args.peer_read else None,
              "peer_input_id":args.peer_input_id,
              "metric_version":"unified-v1","limitations":"Input hashes identify artifacts, not their semantic correctness."}
    out=Path(args.outdir)
    dump(manifest,out/"manifest.json")
    dump(static_html(args.html),out/"html_diagnostics.json")
    dump(result,out/"scores.json")
    print(out/"scores.json")

if __name__=="__main__":main()
