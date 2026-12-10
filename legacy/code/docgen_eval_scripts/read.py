"""OpenAI-compatible vLLM image reader. Manual ChatGPT/Claude uses the same prompt/JSON."""
import argparse
import base64
import json
import mimetypes
import os
from pathlib import Path
from urllib.request import Request, urlopen
from schema import validate, dump, load

def catalog(doc):
    validate(doc,True)
    return {k:[{key:x[key] for key in ("id","label","role","kind","region","aliases") if key in x}
               | ({"cell_ids":[c["id"] for c in x["cells"]]} if k=="tables" else {})
               for x in doc[k]] for k in ("fields","regions","tables")}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",nargs="+",required=True);p.add_argument("--output",required=True)
    p.add_argument("--reference");p.add_argument("--model",default=os.environ.get("VLM_MODEL"))
    p.add_argument("--base-url",default=os.environ.get("VLM_BASE_URL","http://127.0.0.1:8000/v1"))
    p.add_argument("--max-tokens",type=int,default=16384);p.add_argument("--timeout",type=int,default=300)
    p.add_argument("--catalog-only",action="store_true")
    a=p.parse_args()
    if a.catalog_only:
        if not a.reference:p.error("--catalog-only needs --reference")
        dump(catalog(load(a.reference)),a.output);return
    if not a.model:p.error("specify the actual served model ID with --model or VLM_MODEL")
    prompt=(Path(__file__).resolve().parents[3] / "skills" / "docgen-eval" / "references" / "reader_prompt.md").read_text(encoding="utf-8")
    if a.reference:prompt+="\nIdentity catalog (not evidence of presence):\n"+json.dumps(catalog(load(a.reference)),ensure_ascii=False)
    content=[{"type":"text","text":prompt}]
    for page,img in enumerate(a.images,1):
        path=Path(img);mime=mimetypes.guess_type(path.name)[0]
        if mime not in ("image/png","image/jpeg","image/webp"):raise ValueError("unsupported image: "+img)
        content += [{"type":"text","text":f"Page {page}"},{"type":"image_url","image_url":{"url":"data:"+mime+";base64,"+base64.b64encode(path.read_bytes()).decode()}}]
    payload={"model":a.model,"messages":[{"role":"user","content":content}],"temperature":0,"max_tokens":a.max_tokens}
    headers={"Content-Type":"application/json"}
    if os.environ.get("VLM_API_KEY"):headers["Authorization"]="Bearer "+os.environ["VLM_API_KEY"]
    req=Request(a.base_url.rstrip("/")+"/chat/completions",data=json.dumps(payload).encode(),headers=headers)
    with urlopen(req,timeout=a.timeout) as response:raw=json.load(response)
    # Preserve response locally for debugging; may contain sensitive document data.
    dump(raw,a.output+".raw.json")
    choice=raw["choices"][0]
    if choice["finish_reason"]!="stop":raise RuntimeError("incomplete VLM response: "+str(choice["finish_reason"]))
    s=choice["message"]["content"].strip()
    if s.startswith("```") and s.endswith("```"):s=s.split("\n",1)[1].rsplit("```",1)[0].strip()
    result=validate(json.loads(s))
    dump(result,a.output)

if __name__=="__main__":main()
