"""unified-v1 계산식 탐침 (predictions.md 의 P1–P14). 지표 코드는 고치지 않는다.
    PYTHONPATH=history/legacy_unified_eval python experiments/unified_v1_review/probes.py
"""
import copy, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "history/legacy_unified_eval"))
from metrics import score, diversity, document_score, table_score

def doc(fields=(), regions=(), tables=()):
    return {"schema_version":1,"complete":{k:True for k in ("fields","tables","regions")},
            "unknown_ids":{k:[] for k in ("fields","tables","regions")},
            "fields":list(fields),"regions":list(regions),"tables":list(tables)}
def F(i,v,b=(.1,.1,.2,.12),r="R",req=True):
    return {"id":i,"label":i,"region":r,"page":1,"bbox":list(b),"state":"empty" if v=="" else "unreadable" if v is None else "filled","value":v,"required":req}
def G(i,b,o,kind="form"):
    return {"id":i,"role":i,"page":1,"order":o,"bbox":list(b),"kind":kind,"parent":None,"continues_from":None}
def C(i,r,c,rs=1,cs=1,h=()):
    return {"id":i,"row":r,"col":c,"rowspan":rs,"colspan":cs,"headers":list(h)}
R1=[G("R",(.05,.05,.95,.95),1)]
out={}

# P1 row insertion cascade
vals=[f"V{k:02d}" for k in range(1,11)]
ref=doc([F(f"row{k:02d}.amount",v,(.1,.1+.05*k,.3,.14+.05*k)) for k,v in enumerate(vals,1)],R1)
cand=doc([F("row01.amount","",(.1,.15,.3,.19))]+[F(f"row{k+1:02d}.amount",v,(.1,.15+.05*k,.3,.19+.05*k)) for k,v in enumerate(vals,1)],R1)
s=score(ref,cand);out["P1"]={"relation":s["relation_preservation"]["score"],"field":s["field_preservation"]["score"],"extra":s["field_preservation"]["extra"]}

# P2 formatting/OCR vs swap
pairs=[("amt","1,000,000","1000000"),("date","2024.01.05","2024. 01. 05."),("name","김하나","김하니")]
ref=doc([F(i,a) for i,a,_ in pairs],R1)
fmt=doc([F(i,b) for i,_,b in pairs],R1)
swap=doc([F("amt","2024.01.05"),F("date","1,000,000"),F("name","김하나")],R1)
r1=score(ref,fmt)["relation_preservation"];r2=score(ref,swap)["relation_preservation"]
out["P2"]={"format_or_ocr":{"score":r1["score"],"failed":r1["failed"]},"real_swap":{"score":r2["score"],"failed":r2["failed"]},
           "keys_returned":sorted(r1.keys())}

# P3 blank form
ref=doc([F(f"f{k}","") for k in range(20)],R1)
r=score(ref,copy.deepcopy(ref))["relation_preservation"];out["P3"]={"score":r["score"],"expected":r["expected"]}

# P4 double counting
ref=doc([F(f"f{k}",f"v{k}") for k in range(10)],R1);cand=copy.deepcopy(ref);cand["fields"]=cand["fields"][3:]
s=score(ref,cand);out["P4"]={"field":s["field_preservation"]["score"],"relation":s["relation_preservation"]["score"],
    "relation_conditional":s["relation_preservation"]["conditional_accuracy"]}

# P5 one unknown of 50
ref=doc([F(f"f{k}",f"v{k}") for k in range(50)],R1);cand=copy.deepcopy(ref);cand["fields"].pop();cand["complete"]["fields"]=False
f=score(ref,cand)["field_preservation"];out["P5"]={"score":f["score"],"lower":f["lower"],"upper":f["upper"],"unknown":len(f["unknown"])}

# P6/P7 tables
def grid(nr,nc,insert_col=False,prefix="c"):
    cells=[];off=1 if insert_col else 0
    for c in range(nc):cells.append(C(f"h{c}",0,c+off))
    for r in range(1,nr):
        for c in range(nc):cells.append(C(f"r{r}c{c}",r,c+off,h=(f"h{c}",)))
    if insert_col:
        cells.append(C("extra:h",0,0))
        for r in range(1,nr):cells.append(C(f"extra:r{r}",r,0,h=("extra:h",)))
    return cells
def tdoc(cells):return doc(regions=[G("R",(.05,.05,.95,.95),1,"table")],tables=[{"id":"t","region":"R","page":1,"bbox":[.1,.1,.9,.9],"cells":cells}])
a=tdoc(grid(6,8));b=tdoc(grid(6,8,True))
t=table_score(a,b)["tables"]["t"];out["P6"]={"score":t["score"],"parts":{k:round(v["score"],3) for k,v in t["parts"].items()}}
def merged(n_rows,n_cols):
    cells=[C("addr",0,0,cs=2)]+[C(f"x{c}",0,c) for c in range(2,n_cols)]
    cells+=[C(f"r{r}c{c}",r,c) for r in range(1,n_rows) for c in range(n_cols)]
    return cells
def split(cells):
    out=copy.deepcopy(cells);out[0]["colspan"]=1;out.append(C("extra:blank",0,1));return out
small=merged(1,4);big=merged(25,4)
out["P7"]={"small_3cells":table_score(tdoc(small),tdoc(split(small)))["score"],
           "big_%dcells"%len(big):table_score(tdoc(big),tdoc(split(big)))["score"]}

# P8-P11 diversity
REG=[("title",(.07,.02,.93,.08),"title"),("basic",(.07,.10,.93,.30),"form"),("ongoing",(.07,.32,.93,.62),"table"),
     ("once",(.07,.64,.93,.77),"table"),("confirm",(.07,.79,.93,.95),"form")]
def layout(fields_per=6):
    regs=[G(i,b,o,k) for o,(i,b,k) in enumerate(REG,1)];fs=[]
    for i,b,_ in REG[1:]:
        for j in range(fields_per):
            x0=b[0]+.05+(j%2)*.42;y0=b[1]+.02+(j//2)*(b[3]-b[1]-.04)/3
            fs.append(F(f"{i}.f{j}",f"{i}{j}",(x0,y0,x0+.3,y0+.03),i))
    return doc(fs,regs)
base=layout()
def jitter(d,s,seed):
    rnd=random.Random(seed);d=copy.deepcopy(d)
    for x in d["fields"]+d["regions"]:
        b=x["bbox"];n=[min(1,max(0,v+rnd.gauss(0,s))) for v in b]
        if n[2]<=n[0]:n[2]=min(1,n[0]+.01)
        if n[3]<=n[1]:n[3]=min(1,n[1]+.01)
        x["bbox"]=n
    return d
p8={}
for s in (.005,.01,.02):
    vals=[diversity(base,jitter(base,s,2*k),jitter(base,s,2*k+1),"i","i")["score"] for k in range(20)]
    p8[str(s)]={"mean":round(sum(vals)/len(vals),3),"max":round(max(vals),3)}
out["P8"]=p8
scaled=copy.deepcopy(base)
for x in scaled["fields"]+scaled["regions"]:x["bbox"]=[.5+(v-.5)*.9 for v in x["bbox"]]
d=diversity(base,base,scaled,"i","i");out["P9"]={"score":d["score"],"components":d["components"]}
ocr=copy.deepcopy(base);ocr["fields"][0]["value"]+="x"
out["P10"]=diversity(base,base,ocr,"i","i")["status"]
sp=copy.deepcopy(base);r=next(x for x in sp["regions"] if x["id"]=="ongoing");b=r["bbox"]
r["bbox"]=[b[0],b[1],b[2],.47];sp["regions"].append(G("ongoing2",(b[0],.47,b[2],b[3]),99,"table"))
out["P11"]=diversity(base,base,sp,"i","i")["status"]

# P12-P14 document structure
SIX=[("a",(.07,.02,.93,.08)),("b",(.07,.10,.93,.20)),("c",(.07,.22,.93,.35)),("d",(.07,.37,.93,.55)),("e",(.07,.57,.93,.75)),("f",(.07,.77,.93,.95))]
def stack(order):
    ys=[b for _,b in SIX];return doc(regions=[G(i,(ys[k][0],ys[k][1],ys[k][2],ys[k][3]),k+1) for k,i in enumerate(order)])
ref=stack("abcdef")
out["P12"]={"adjacent_swap_cd":document_score(ref,stack("abdcef"))["score"],"last_to_first":document_score(ref,stack("fabcde"))["score"],
            "full_reverse":document_score(ref,stack("fedcba"))["score"]}
gap=copy.deepcopy(ref)
for x in gap["regions"][3:]:x["bbox"]=[x["bbox"][0],min(.99,x["bbox"][1]+.25),x["bbox"][2],min(1,x["bbox"][3]+.25)]
for x in gap["regions"][3:]:x["bbox"][3]=max(x["bbox"][3],x["bbox"][1]+.01)
ds=document_score(ref,gap);out["P13"]={"score":ds["score"],"mean_bbox_delta":round(ds["mean_bbox_delta"],4)}
diag=doc(regions=[G("x",(.10,.10,.40,.30),1),G("y",(.40,.30,.70,.50),2)])   # centers dx=0.30, dy=0.20
d2=copy.deepcopy(diag);d2["regions"][1]["bbox"]=[.36,.33,.66,.53]            # dx=.26 dy=.23 -> still right
d3=copy.deepcopy(diag);d3["regions"][1]["bbox"]=[.34,.36,.64,.56]            # dx=.24 dy=.26 -> below (moved 0.06)
out["P14"]={"shift_0.03":document_score(diag,d2)["score"],"shift_0.06":document_score(diag,d3)["score"]}

Path(__file__).with_name("probe_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=1))
