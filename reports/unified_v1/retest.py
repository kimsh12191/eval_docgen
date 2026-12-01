"""Scoped visual regression of archived cards. Run from root with PYTHONPATH=unified_eval.
GPT observations after viewing the images; not blinded/human gold. Values tokenized,
boxes approximate; scoped references only. Does not launch a browser or assert provenance.
"""
import copy
from pathlib import Path
from metrics import score, diversity, dump, validate
OUT=Path(__file__).parent
def doc(fields=(),regions=(),tables=()):
    return {"schema_version":1,"complete":{k:True for k in ("fields","tables","regions")},"unknown_ids":{k:[] for k in ("fields","tables","regions")},"fields":list(fields),"regions":list(regions),"tables":list(tables)}
def region(i,b,order=1,kind="form"):
    return {"id":i,"role":i,"page":1,"order":order,"bbox":list(b),"kind":kind,"parent":None,"continues_from":None}
def field(i,v,b=(.1,.1,.8,.2),r="scope"):
    return {"id":i,"label":i,"region":r,"page":1,"bbox":list(b),"state":"empty" if v=="" else "unreadable" if v is None else "filled","value":v,"required":True}
def fd(items):return doc([field(i,v) for i,v in items],[region("scope",(.01,.01,.99,.99))])
def cell(i,r,c,rs=1,cs=1,headers=()):return {"id":i,"row":r,"col":c,"rowspan":rs,"colspan":cs,"headers":list(headers)}
def td(cells):return doc(regions=[region("scope",(.01,.01,.99,.99),kind="table")],tables=[{"id":"target_table","region":"scope","page":1,"bbox":[.01,.01,.99,.99],"cells":cells}])
rows={};reads={}
def put(key,metric,ref=None,cand=None,audit=None,peer=None):
    if ref is None:
        rows[key]={"score":None,"status":"withheld"};return
    result=score(ref,cand,audit)
    if peer is not None:
        validate(peer);result["diversity"]=diversity(ref,cand,peer,"same-scoped-input","same-scoped-input")
    rows[key]=result[metric]
    reads[key]={"reference":ref,"candidate":cand,**({"peer":peer} if peer is not None else {}),**({"audit":audit} if audit is not None else {})}
F="field_preservation";R="relation_preservation";T="table_structure";D="diversity";M="document_structure"
basic=fd([("name","TOKEN_NAME"),("birth","TOKEN_BIRTH"),("plan",""),("account","TOKEN_ACCOUNT")])
blank=fd([("name",""),("birth","TOKEN_BIRTH"),("plan",""),("account","TOKEN_ACCOUNT")])
removed=fd([("birth","TOKEN_BIRTH"),("plan",""),("account","TOKEN_ACCOUNT")])
put("f-blank",F,basic,blank);put("f-remove",F,basic,removed)
labels="building_id unique_id name household_count site lot road land_area floor_area zoning district zone building_area far_area structure use coverage far height roof landscaping public_space setback_area setback_distance".split()
archive=fd([(x,"") for x in labels]);archive2=fd([(x,"") for x in labels])
put("f-archive",F,archive,archive2)
for key,label in [("f-83772145","TO"),("f-87137840","DATE")]:
    put(key,F,fd([(label,"TOKEN_VALUE")]),fd([]))
r=fd([("gic.amount","85"),("deposit.amount","15")])
r_same=fd([("gic.amount","85"),("deposit.amount","15")])
r_swap=fd([("gic.amount","15"),("deposit.amount","85")])
put("r-move",R,r,r_same);put("r-swap",R,r_same,r_swap);put("r-archive",R,archive,archive2)
for key,other in [("r-83573282","From"),("r-83594639","To")]:
    put(key,R,fd([("Date","TOKEN_DATE"),(other,"TOKEN_PERSON")]),fd([("Date","TOKEN_PERSON"),(other,"TOKEN_DATE")]))
for key,state,asset in [("s-wrap","pass","s-wrap-before.webp"),("s-clip","fail","s-clip-after.webp"),("s-overlap","fail","s-overlap-after.webp"),("s-self","fail","s-self-after.webp")]:
    put(key,"robustness",doc(),doc(),audit={"cases":[{"id":key,"status":state,"evidence":["../assets/"+asset]}]})
a=td([cell("address",0,0,cs=2),cell("lot",0,2),cell("road",0,3)])
b=td([cell("address",0,0),cell("extra:blank",0,1),cell("lot",0,2),cell("road",0,3)])
put("t-light",T,a,a);put("t-split",T,a,b)
header=["category","current","previous1","previous2","association","total"]
income=td([cell("head."+h,0,i) for i,h in enumerate(header)]+[cell("r"+str(j)+"."+h,j,i,headers=("head."+h,)) for j in (1,2) for i,h in enumerate(header)])
put("t-original",T,income,income)
tax=td([cell("name",0,0),cell("id",0,1),cell("address",1,0,cs=2)])
tax_split=td([cell("name",0,0),cell("id",0,1),cell("address",1,0),cell("extra:blank",1,1)])
put("t-tax",T,tax,tax_split);put("t-tax-close",T,tax,tax_split)
def pension(which):
    if which=="single":
        reg=[("title",(.07,.02,.93,.08),"title"),("stamp",(.07,.088,.93,.19),"form"),("basic",(.073,.20,.93,.282),"form"),("ongoing",(.073,.31,.93,.631),"table"),("once",(.073,.66,.93,.773),"table"),("confirm",(.073,.79,.93,.945),"form")]
        f=[("gic","85",(.81,.37,.925,.39),"ongoing"),("deposit","15",(.81,.39,.925,.41),"ongoing"),("once.amount","100",(.81,.712,.925,.735),"once")]
    else:
        reg=[("title",(.07,.02,.93,.08),"title"),("stamp",(.07,.088,.93,.19),"form"),("basic",(.073,.20,.93,.282),"form"),("ongoing",(.073,.31,.63,.637),"table"),("once",(.647,.32,.925,.462),"table"),("confirm",(.073,.667,.93,.845),"form")]
        f=[("gic","85",(.51,.37,.627,.39),"ongoing"),("deposit","15",(.51,.39,.627,.41),"ongoing"),("once.amount","100",(.806,.403,.923,.423),"once")]
    return doc([field(i,v,b,r) for i,v,b,r in f],[region(i,b,j,k) for j,(i,b,k) in enumerate(reg,1)])
p1=pension("single");p2=pension("reflow")
put("d-reflow",D,p1,p1,peer=p2)
shift=doc([field("gic","85",(.645,.37,.738,.39),"ongoing"),field("deposit","15",(.645,.39,.738,.41),"ongoing"),field("once.amount","100",(.645,.72,.738,.74),"once")],[region("ongoing",(.058,.30,.739,.632),1,"table"),region("once",(.058,.66,.739,.775),2,"table")])
shifted=copy.deepcopy(shift)
for x in shifted["fields"]+shifted["regions"]:
    x["bbox"]=[min(1,v+99/980) if j%2==0 else v for j,v in enumerate(x["bbox"])]
put("d-shift",D,shift,shift,peer=shifted);put("d-anchor",D);put("d-block",D)
bs=doc(regions=[region("title",(.3,.1,.78,.17),1,"title"),region("basic",(.07,.187,.93,.455),2,"form"),region("detail",(.07,.455,.93,.70),3,"table"),region("issue",(.07,.71,.93,.91),4,"signature")])
bc=doc(regions=[region("title",(.35,.10,.72,.17),1,"title"),region("basic",(.068,.187,.93,.46),2,"form"),region("detail",(.068,.46,.93,.69),3,"table"),region("issue",(.068,.70,.93,.90),4,"signature")])
put("m-building_actual",M,bs,bc)
def major(items):return doc(regions=[region(i,b,j,k) for j,(i,b,k) in enumerate(items,1)])
base=[("title",(.07,.01,.94,.082),"title"),("stamp",(.073,.088,.926,.189),"form"),("basic",(.073,.195,.926,.281),"form"),("ongoing",(.073,.289,.926,.624),"table"),("once",(.073,.648,.926,.766),"table"),("confirm",(.073,.776,.926,.961),"form")]
src=major(base)
swapped=major(base[:3]+[("once",(.073,.29,.926,.41),"table"),("ongoing",(.073,.413,.926,.75),"table"),("confirm",(.073,.762,.926,.961),"form")])
put("m-pension_swapped",M,src,swapped)
put("m-pension_reflow",M,src,doc(regions=p2["regions"]))
cropped=major([("title",(.03,.02,.96,.09),"title"),("stamp",(.067,.112,.954,.234),"form"),("basic",(.045,.246,.98,.488),"form"),("ongoing",(.045,.50,.954,.817),"table"),("once",(.045,.832,.954,.937),"table")])
cropped["complete"]["regions"]=False;cropped["unknown_ids"]["regions"]=["confirm"]
put("m-pension_cropped",M,src,cropped)
gap=major([("title",(.07,.01,.94,.08),"title"),("stamp",(.073,.067,.926,.148),"form"),("basic",(.073,.154,.926,.22),"form"),("ongoing",(.073,.229,.926,.50),"table"),("once",(.073,.725,.926,.818),"table"),("confirm",(.073,.825,.926,.97),"form")])
put("m-pension_gap",M,src,gap)
assert len(rows)==28
# Assert the recorded results against the reproducible scores (not independent ground truth).
import json, math
summary=json.loads((OUT/"summary.json").read_text(encoding="utf-8"))
for c in summary["cases"]:
    got=rows[c["key"]]["score"];expected=c["new_score"]
    assert (got is None and expected is None) or (got is not None and expected is not None and math.isclose(got,expected,abs_tol=1e-12)), (c["key"],got,expected)
dump({"scope":"scoped regression only","scores":rows,"reads":reads},OUT/"results.json")
print("28 recorded case scores reproduced")
