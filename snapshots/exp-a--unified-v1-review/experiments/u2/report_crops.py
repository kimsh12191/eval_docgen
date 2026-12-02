import json, io, base64
from PIL import Image, ImageDraw, ImageFont
B="experiments/u2/forms"
FONT=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",22)
def man(f,v): return json.load(open(f"{B}/{f}/{v}.manifest.json"))
def img(f,v): return Image.open(f"{B}/{f}/{v}_p1.png").convert("RGB")
def enc(im,w=480,q=62):
    if im.width>w: im=im.resize((w,int(im.height*w/im.width)),Image.LANCZOS)
    b=io.BytesIO(); im.save(b,"WEBP",quality=q); return "data:image/webp;base64,"+base64.b64encode(b.getvalue()).decode()
def block_of(f,v,field=None,text=None):
    for b in man(f,v)["blocks"]:
        if (field and any(x.split("#")[0]==field for x in b["fields"])) or (text and text in b["text"]): return b["bbox"]
    raise KeyError((f,v,field,text))
def union(f,v,ids):
    fs={x["id"]:x["bbox"] for x in man(f,v)["fields"]}; bs=[fs[i] for i in ids]
    return [min(b[0] for b in bs),min(b[1] for b in bs),max(b[2] for b in bs),max(b[3] for b in bs)]
def crop(f,v,box,pad=(0.01,0.01),full_width=True,marks=()):
    im=img(f,v); W,H=im.size
    x0,y0,x1,y1=box
    if full_width: x0,x1=0.04,0.96
    r=(int(max(0,x0-pad[0])*W),int(max(0,y0-pad[1])*H),int(min(1,x1+pad[0])*W),int(min(1,y1+pad[1])*H))
    if marks:
        d=ImageDraw.Draw(im); fs={x["id"]:x["bbox"] for x in man(f,v)["fields"]}
        for fid,label in marks:
            b=fs[fid]; bb=[b[0]*W-4,b[1]*H-4,b[2]*W+4,b[3]*H+4]
            d.rectangle(bb,outline=(214,40,40),width=4)
            lw=d.textlength(label,font=FONT)+12; lx=min(bb[0],0.965*W-lw)
            d.rectangle([lx,bb[1]-30,lx+lw,bb[1]],fill=(214,40,40)); d.text((lx+6,bb[1]-28),label,fill="white",font=FONT)
    return im.crop(r)
def thumb(f,v,w=240): return enc(img(f,v),w,55)
out={}
def pair(key,f,v1,v2,box1,box2=None,**kw):
    out[key+"_a"]=enc(crop(f,v1,box1,**kw)); out[key+"_b"]=enc(crop(f,v2,box2 or box1,**{k:x for k,x in kw.items() if k!="marks"} | ({"marks":kw.get("marks_b")} if kw.get("marks_b") else {})))
# M1 ok: pay slotdrop calc table
out["m1ok_a"]=enc(crop("pay","I",block_of("pay","I",field="calc_methods.1.item")))
out["m1ok_b"]=enc(crop("pay","slotdrop",block_of("pay","slotdrop",field="calc_methods.1.item")))
# M1/M7 bad: emp swap letterhead
hb=block_of("emp","I",field="company.address")
out["emphead_a"]=enc(crop("emp","I",hb)); out["emphead_b"]=enc(crop("emp","swap",block_of("emp","swap",field="company.address")))
# M2 ok: pay swap employee + detail top
u=union("pay","I",["employee.birth","payments.0.amount"]); out["m2ok_a"]=enc(crop("pay","I",u)); out["m2ok_b"]=enc(crop("pay","swap",union("pay","swap",["employee.birth","payments.0.amount"])))
# M2 bad: wth hide work.bonus
u=union("wth","I",["work.salary","work.bonus","work.total"]); out["m2bad_a"]=enc(crop("wth","I",u,pad=(0.01,0.02))); out["m2bad_b"]=enc(crop("wth","hide",union("wth","hide",["work.salary","work.bonus","work.total"]),pad=(0.01,0.02)))
# M3 ok: pay stress_I vs stress_clip detail
out["m3ok_a"]=enc(crop("pay","stress_I",block_of("pay","stress_I",field="deductions.5.name"))); out["m3ok_b"]=enc(crop("pay","stress_clip",block_of("pay","stress_clip",field="deductions.5.name")))
# M3 bad: emp stress_I vs stress_clip employment section
out["m3bad_a"]=enc(crop("emp","stress_I",block_of("emp","stress_I",field="employment.period"))); out["m3bad_b"]=enc(crop("emp","stress_clip",block_of("emp","stress_clip",field="employment.period")))
# M4 ok: pay addcol detail
out["m4ok_a"]=enc(crop("pay","I",block_of("pay","I",field="payments.0.name"))); out["m4ok_b"]=enc(crop("pay","addcol",block_of("pay","addcol",field="payments.0.name")))
# M4 bad: ovs addcol remittance table
out["m4miss_a"]=enc(crop("ovs","I",block_of("ovs","I",field="remittance.currency"))); out["m4miss_b"]=enc(crop("ovs","addcol",block_of("ovs","addcol",field="remittance.currency")))
# M4 bad: pay split header (top part of detail block)
b=block_of("pay","I",field="payments.0.name"); hb=[b[0],b[1],b[2],b[1]+0.06]
out["m4split_a"]=enc(crop("pay","I",hb,pad=(0.01,0.005))); out["m4split_b"]=enc(crop("pay","split",hb,pad=(0.01,0.005)))
# M4 bad: ovs format (false alarm)
out["m4fa_a"]=enc(crop("ovs","I",block_of("ovs","I",field="remittance.currency"))); out["m4fa_b"]=enc(crop("ovs","format",block_of("ovs","format",field="remittance.currency")))
# thumbs
for f,v in (("pay","I"),("pay","reorder"),("pay","shiftscale"),("pay","gen_opus"),("ovs","I"),("ovs","reorder"),("wth","I"),("wth","reorder")):
    out[f"t_{f}_{v}"]=thumb(f,v)
# M7 ok: pay mislabel deductions.1.amount <-> payments.2.amount
u=union("pay","copy",["deductions.1.amount","payments.2.amount"])
out["m7ok_a"]=enc(crop("pay","copy",u,pad=(0.01,0.03),marks=[("deductions.1.amount","deductions.1.amount"),("payments.2.amount","payments.2.amount")]))
out["m7ok_b"]=enc(crop("pay","mislabel",union("pay","mislabel",["deductions.1.amount","payments.2.amount"]),pad=(0.01,0.03),marks=[("deductions.1.amount","deductions.1.amount"),("payments.2.amount","payments.2.amount")]))
# M7 bad: wth effective rate
u=union("wth","I",["tax.effective_rate"]); out["m7bad_a"]=enc(crop("wth","I",u,pad=(0.01,0.04),marks=[("tax.effective_rate","tax.effective_rate")]))
json.dump(out,open("/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/crops.json","w"))
print(len(out), sum(len(v) for v in out.values())//1024,"KB")
