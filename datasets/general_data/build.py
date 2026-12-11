"""Build the general_data image pairs and pixel-bound review metadata."""
import argparse
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from forms import DATA, ROOT, M1, M2, U2, FORMS, PRIMARY, RECORD, baseline, origin, original_layout, reserve, mutate_record, soup

sys.path.insert(0, str(DATA.parent))
from pipelines.m3_global.structure import score, stacked

KEYS = "M1_A M1_B_schema M1_B_instance M2_A M2_B M3_A M3_B".split()
TYPES = ["value_only","synonymous_label","style_only","existing_invalid_record","new_invalid_record",
         "region_move_overlap","region_move_disjoint","region_swap","region_missing","region_added"]
NA = "not_applicable"
MAY = "conditional"
STABLE = "stable"
DOWN = "down"

def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def relative(p):
    return p.relative_to(DATA).as_posix()

def inputs(pid, side):
    p = ROOT / side / pid
    p.mkdir(parents=True, exist_ok=True)
    return p

def expected(**changes):
    return {key: changes.get(key, STABLE) for key in KEYS}

def read_rows(folder):
    return [json.loads(line) for line in (folder/"ground_truth/expected.jsonl").read_text(encoding="utf-8").splitlines()]

def render(page, path, pid, side):
    page.goto(path.as_uri())
    page.evaluate("document.fonts.ready")
    sheets = page.locator("main, body > .page")
    bounds = {}
    for n, sheet in enumerate(sheets.all(), 1):
        rect = sheet.bounding_box()
        for node in sheet.locator("article").all():
            b = node.bounding_box()
            name = node.locator("h2").first.inner_text()
            x,y = b["x"]-rect["x"], b["y"]-rect["y"]
            coords = [round(z) for z in (x,y,x+b["width"],y+b["height"])]
            assert min(coords)>=0 and coords[2]<=rect["width"]+1 and coords[3]<=rect["height"]+1,(pid,name,coords)
            bounds[name] = {"page":n, "xyxy":coords}
        sheet.screenshot(path=str(inputs(pid,side)/f"p{n:02}.png"))
    assert sheets.count()
    for old_page in inputs(pid,side).glob("p[0-9][0-9].png"):
        if int(old_page.stem[1:]) > sheets.count():
            old_page.unlink()
    return bounds

def m3_reference(boxes, pid):
    converted = []
    for side, coords in zip(("src","gen"),boxes):
        result = {}
        for name,b in coords.items():
            n = b["page"]
            with Image.open(ROOT/side/pid/f"p{n:02}.png") as im:
                w,h = im.size
            result[name] = stacked(n, [v*1000/(h if i%2 else w) for i,v in enumerate(b["xyxy"])])
        converted.append(result)
    a,b = converted
    return score(a,b,[{"id":k,"box":b[k]} for k in b.keys()-a.keys()],set())

def generate(page, pid, f, t):
    full_layout = t in (1,2,3)
    doc = original_layout(f) if full_layout else baseline(f)
    rec = t in (4,5)
    if rec:
        reserve(doc,f)
        if f == "pay":
            # Detail ledger without payroll totals. A newly entered item has no downstream total to change.
            for tr in doc.select("#r1 tr")[-2:]:
                tr.decompose()
    source = ROOT/"review/html"/f"{pid}_src.html"
    candidate = source.with_name(f"{pid}_gen.html")
    put(source,str(doc))
    before = render(page,source,pid,"src")
    selector = "#r1" if full_layout and f=="F01" and t==1 else "#r0"
    def layout_cells():
        return page.locator("th,td,dt,dd").evaluate_all(
            "nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})")
    if rec:
        record_cells = layout_cells()
    if full_layout:
        original_cells = layout_cells()
        rect = page.locator(selector).bounding_box()
    e = expected()
    if f in ("emp","ovs","F01"):
        e["M1_B_instance"] = NA if f=="emp" else MAY
    if f=="emp":
        e["M2_B"] = NA
    names = FORMS[f][2]
    region = names[0] if names else "매출과세표준"
    target_page = 1
    events = []
    meta = {}
    if t == 1:
        field,value = FORMS[f][4:6]
        if f=="F01":
            field,value,region = "property.unit","116동 2305호",names[1]
        cell = doc.select_one(f'[data-field="{field}"]')
        old = cell.text
        assert len(old)==len(value)
        cell.string = value
        detail = f"{field} 값 {old} → {value}"
        meta["field_ids"] = [field]
    elif t == 2:
        old,value = FORMS[f][6:]
        text = doc.select_one("#r0").find(string=lambda x: x and x.strip()==old)
        assert text
        text.replace_with(value)
        detail = f"{region}의 {old} → {value}"
    elif t == 3:
        style=doc.new_tag("style")
        style.string = "#r0 th{background:#dce7eb;color:#243c49;border-color:#34556c;box-shadow:inset 0 0 0 1px #728590} #r0 td{border-color:#34556c}"
        if f=="F02":
            style.string += " #r0 .num{font-family:Consolas,monospace}"
        doc.head.append(style)
        detail = f"{region} 머리글의 글자·배경색과 셀 테두리 색·굵기 변경"
        if f=="F02":
            detail+=" · 면적 숫자 글꼴 변경"
    elif rec:
        region,detail,target_page = mutate_record(doc,f,t==5)
        e["M1_B_instance"] = DOWN
        meta.update(invalid_records=1, record_scope="new" if t==5 else "existing")
        events = ["invalid_record"]
    elif t in (6,7,8):
        a = doc.select_one("#r0")
        b = doc.select_one("#r1")
        if t == 8:
            a["style"],b["style"] = b["style"],a["style"]
            detail = f"{region} ↔ {names[1]} (제목 및 내부 셀 동반)"
        else:
            dy = 24 if t==6 else before[region]["xyxy"][3]-before[region]["xyxy"][1]+16
            a["style"] += f";transform:translateY({dy}px)"
            detail = f"{region}을 아래로 {dy}px 이동"
        events = [TYPES[t-1]]
    elif t == 11:
        table=doc.select_one("#r0 table")
        cards=soup('<div style="display:flex;gap:12px;align-items:flex-start"></div>').div
        for cell in table.select("th"):
            box=soup('<div style="background:#e8eef1;border-radius:8px;padding:8px 12px"></div>').div
            label=soup("<strong></strong>").strong
            label.string=cell.get_text(strip=True)
            box.append(label)
            box.append(doc.new_tag("br"))
            box.append(cell.find_next_sibling("td").extract())
            box.td.unwrap()
            cards.append(box)
        table.replace_with(cards)
        detail="근로자 정보 5개 라벨·값을 독립 카드로 배치. 표의 공통 셀 경계가 사라짐"
        events=["representation_changed"]
        e.update(M2_A=DOWN,M2_B=DOWN)
        meta["target_region_expected_score"]={"M2_B":0}
    elif t == 9:
        node = doc.select_one("#r0")
        meta["removed_field_ids"] = [x["data-field"] for x in node.select("[data-field]")]
        node.decompose()
        detail = f"{region} 제목·전체 항목 제거, 자리 비움"
        e.update(M1_A=DOWN,M1_B_schema=DOWN,M2_A=DOWN,M2_B=NA if f=="emp" else DOWN)
        if f=="F02":
            e["M1_B_instance"]=STABLE
        events = ["missing_region"]
    else:
        region = "문서 보존 관리"
        # The non-grid letter uses a matching definition list in the extra region.
        content = ('<dl><dt>보존기간</dt><dd>5년</dd><dt>보존함 번호</dt><dd>가-07</dd></dl>' if f=="emp"
                   else '<table><tr><th>보존기간</th><td>5년</td><th>보존함 번호</th><td>가-07</td></tr></table>')
        top = 440 if f=="ovs" else 520
        doc.main.append(soup(f'<article style="left:56px;top:{top}px;width:600px"><h2>{region}</h2>{content}</article>'))
        detail = "빈 공간에 보존기간·보존함 번호가 있는 업무 영역 추가"
        e.update(M1_A=DOWN,M1_B_schema=DOWN,M2_A=MAY,M2_B=NA if f=="emp" else MAY)
        events = ["extra_region"]
        meta["added_fields"] = ["보존기간","보존함 번호"]
    put(candidate,str(doc))
    after = render(page,candidate,pid,"gen")
    if rec:
        assert record_cells==layout_cells(),(pid,"record grid changed")
    if full_layout:
        assert original_cells==layout_cells(),(pid,"cell geometry changed")
        meta["local_target_xyxy"] = [int(rect["x"])-2,int(rect["y"])-2,
                                     int(rect["x"]+rect["width"])+2,int(rect["y"]+rect["height"])+2]
    if before:
        from itertools import combinations
        from pipelines.m3_global.structure import intersects
        for left,right in combinations(after.values(),2):
            assert left["page"]!=right["page"] or not intersects(left["xyxy"],right["xyxy"]),(pid,"colliding regions")
        geom = m3_reference((before,after),pid)
        for comp in ("A","B"):
            e["M3_"+comp] = STABLE if geom[comp]["score"]==1 else DOWN
        if t in (6,7,8):
            assert (e["M3_A"],e["M3_B"]) == {6:(STABLE,STABLE),7:(DOWN,STABLE),8:(DOWN,DOWN)}[t],(pid,geom)
        meta.update(region_boxes_px={"src":before,"gen":after},m3_given_annotated_regions=geom)
    code = dict(e)
    if t==5:
        code["M1_B_instance"] = STABLE
    if rec:
        meta["current_code_invalid_records"] = int(t==4)
    if t==9:
        meta["missing_region_scores"] = {"M2_A":0,"M2_B":None if f=="emp" else 0}
    if t==10:
        meta["extra_region_document_weight"] = {"M2_A":0,"M2_B":0}
        code.update(M2_A=STABLE,M2_B=e["M2_B"] if f=="emp" else STABLE)
    return dict(form_id=f,mutation=TYPES[t-1] if t<=10 else "table_to_cards",type_id=t if t<=10 else None,target_page=target_page,target_region=region,
                changed_elements=[detail],expected=e,current_code_expected=code,expected_events=events,
                origin_html=relative(origin(f)),reused_images=False,**meta)

# Reference PNGs are copied byte for byte, including unchanged pages.
M1_CASES = {"P0206":"field_missing","P0243":"field_added","P0126":"field_wrong_parent",
            "P0055":"table_to_cards","P0271":"new_record_before_birth","P0115":"valid_record_added",
            "P0276":"valid_record_added"}
M2_CASES = {"P0020":"identity","P0025":"label_position_swap","P0033":"cell_split","P0036":"cell_merge",
            "P0049":"mixed_split_merge","P0002":"cell_split","P0050":"mixed_cell_edit"}

EXTRA_M2={"P0029":"grid_to_list","P0031":"natural_code_loss","P0032":"natural_table_overlap"}

def reuse(pid, folder, old):
    gt = next(r for r in read_rows(folder) if r.get("id",r.get("pair_id"))==old)
    if folder==M1:
        f=gt["form_id"]
        g=gt["expected"]
        kind=M1_CASES[old]
        detail=" · ".join(filter(None,(g["label"],g["detail"])))
        region={"F01":"계약 당사자","F02":"건축물 명세","F04":"가족사항","F05":"자격득실 내역"}[f]
        e=expected(M1_A=DOWN if g["A"]["edit_ops"] else STABLE,
                   M1_B_schema=DOWN if g["B"]["edit_ops"] else STABLE,M2_A=MAY,M2_B=MAY,M3_A=MAY,M3_B=MAY)
        if kind=="table_to_cards":
            e["M2_B"]=DOWN
        if f=="F01":
            e["M1_B_instance"]=MAY
        page=1
        meta={"upstream_expected":g,"compound":True,"uncertainty":"원본 대조 자료에서 표 재조판·페이지 높이 변화가 국소 또는 전역 판정에 미치는 영향은 영역 대응에 의존한다."}
        if old=="P0206":
            e.update(M2_A=STABLE,M2_B=DOWN,M3_A=STABLE,M3_B=STABLE)
            meta.update(compound=True,uncertainty="라벨·값 제거와 함께 경계 한 곳이 사라진다. 대응되는 나머지 라벨과 업무 영역 위치는 유지된다.")
        if old=="P0055":
            e["M2_B"]=MAY
            meta["uncertainty"]="카드 배경과 바깥 구획이 바뀌지만 내부 표 격자는 상당 부분 남는다. 추출 격자의 경계에 따라 B가 달라진다."
        if g["instance"].get("invalid")==0:
            meta["invalid_records"]=0
        if old=="P0271":
            detail="직장피부양자 행의 취득일(1989.01.01)이 등록번호의 생년월일(1990.02.10)보다 앞섬"
            e["M1_B_instance"]=DOWN
            meta.update(invalid_records=1,current_code_invalid_records=0,
                        uncertainty="원천 정답은 정상 추가로 기록했다. 생년월일과 취득일을 함께 읽으면 신규 레코드 오류이며 표 높이도 달라진다.")
    else:
        f,kind,page,region,detail=gt["form"],(M2_CASES | EXTRA_M2)[old],gt["target_page"],gt["region"],gt["expected_change"]
        e=expected(M2_A=gt["A"],M2_B=gt["B"])
        if kind=="mixed_cell_edit":
            e.update(M1_B_instance=MAY,M1_B_schema=MAY)
        meta={"upstream_expected":gt,"crop_hint":gt["roi_px"],"compound":kind.startswith("mixed")}
        if old=="P0029":
            e["M2_B"]=DOWN
            meta["target_region_expected_score"]={"M2_B":0}
        if old in ("P0031","P0032"):
            e=dict.fromkeys(KEYS,MAY)
            if old=="P0031":
                e["M2_B"]=DOWN
            boxes=[a["box"] for a in gt["origins"].values()]
            meta.update(compound=True,crop_hint=[min(b[0] for b in boxes),min(b[1] for b in boxes),
                                                  max(b[2] for b in boxes),max(b[3] for b in boxes)],
                        uncertainty="자연 생성 전체 페이지에 다른 조판 차이가 있다. 원천 판정은 상단 코드 표에 한정한다.",
                        target_region_expected={"M2_A":MAY,"M2_B":e["M2_B"]})
    paths={}
    for side in ("src","gen"):
        source=folder/side/old
        paths[side]=relative(source)
        for p in sorted(source.glob("p*.png")):
            shutil.copyfile(p,inputs(pid,side)/p.name)
    return dict(form_id=f,mutation=kind,target_page=page,target_region=region,changed_elements=[detail],
                expected=e,current_code_expected={**e,**({"M1_B_instance":STABLE} if kind=="new_record_before_birth" else {})},expected_events=[kind] if kind!="identity" else [],
                reused_images=True,origin_paths=paths,original_pair_id=old,**meta)

def reuse_style(pid,f):
    variant="restyle" if f=="emp" else "lightlines"
    paths={}
    for side,v in (("src","I"),("gen",variant)):
        source=U2/f/f"{v}_p1.png"
        paths[side]=relative(source)
        shutil.copyfile(source,inputs(pid,side)/"p01.png")
    e=expected()
    if f=="emp":
        e.update(M1_B_instance=NA,M2_B=NA)
    if f=="ovs":
        e["M1_B_instance"]=MAY
    return dict(form_id=f,mutation=TYPES[2],type_id=3,target_page=1,target_region="문서 제목" if f=="emp" else "표 경계",
                changed_elements=["제목 글자색 변경" if f=="emp" else "같은 구획선의 색을 연회색으로 변경"],
                expected=e,current_code_expected=dict(e),expected_events=[],reused_images=True,
                original_pair_id=f"u2/{f}/{variant}",origin_paths=paths)

def compare_pixels(pid,row):
    src=sorted(inputs(pid,"src").glob("*.png"))
    gen=sorted(inputs(pid,"gen").glob("*.png"))
    assert [p.name for p in src]==[p.name for p in gen]
    row["page_count"]=len(src)
    diffs={}
    for i,(a,b) in enumerate(zip(src,gen),1):
        with Image.open(a) as first, Image.open(b) as second:
            pair=[im.convert("RGB") for im in (first,second)]
            w,h=max(im.width for im in pair),max(im.height for im in pair)
            canvases=[Image.new("RGB",(w,h),"white") for _ in pair]
            for canvas,im in zip(canvases,pair):
                canvas.paste(im)
            diff=ImageChops.difference(*canvases).getbbox()
            if diff:
                diffs[str(i)]=diff
            if i!=row["target_page"]:
                continue
            roi=row.pop("crop_hint",None)
            if not roi:
                x,y,r,s=diff or (0,0,w,h)
                roi=[max(0,x-40),max(0,y-50),min(w,r+40),min(h,s+50)]
                if row.get("type_id") in (4,5):
                    if row["form_id"]=="F14":
                        roi=[65,395,730,min(h,s+30)]
                    else:
                        roi=row["region_boxes_px"]["src"][row["target_region"]]["xyxy"]
            row["crop_bbox_px"]=roi
            for side,im in zip(("src","gen"),canvases):
                im.crop(roi).save(ROOT/"review/crops"/f"{pid}_{side}.png")
    row["pixel_diff_bbox_by_page"]=diffs
    assert bool(diffs)==(row["mutation"]!="identity")
    if not row["reused_images"]:
        assert list(diffs)==[str(row["target_page"])]
        # Prove pixel equality outside the targeted region(s), including inter-region whitespace.
        if "region_boxes_px" in row:
            from PIL import ImageDraw
            i=row["target_page"]-1
            with Image.open(src[i]) as a, Image.open(gen[i]) as b:
                residual=ImageChops.difference(a.convert("RGB"),b.convert("RGB"))
                allowed=[row["target_region"]]
                if row.get("type_id")==8:
                    allowed.append(FORMS[row["form_id"]][2][1])
                draw=ImageDraw.Draw(residual)
                for coords in row["region_boxes_px"].values():
                    for name in allowed:
                        if name in coords:
                            draw.rectangle(coords[name]["xyxy"],fill="black")
                if row.get("type_id") in (6,7,8):
                    for name in allowed:
                        first=row["region_boxes_px"]["src"][name]["xyxy"]
                        second=row["region_boxes_px"]["gen"][name]["xyxy"]
                        tile_a,tile_b=a.crop(first),b.crop(second)
                        assert tile_a.size==tile_b.size and not ImageChops.difference(tile_a,tile_b).getbbox(),(pid,name)
                assert not residual.getbbox(),(pid,"outside target",residual.getbbox())
    if "local_target_xyxy" in row:
        x,y,r,s=diffs["1"]
        a,b,c,d=row["local_target_xyxy"]
        assert a<=x<=r<=c and b<=y<=s<=d,(pid,"local change spilled",diffs,row["local_target_xyxy"])
    return [*src,*gen]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--chromium",type=Path)
    args=parser.parse_args()
    for d in ("review/crops","ground_truth","subsets"):
        (ROOT/d).mkdir(parents=True,exist_ok=True)
    plan=[(t,f) for t in range(1,11) for f in (RECORD if t in (4,5) else PRIMARY)]
    plan += [(folder,old) for folder,cases in ((M1,M1_CASES),(M2,M2_CASES)) for old in cases]
    random.Random(607).shuffle(plan)
    plan.extend((M2,old) for old in EXTRA_M2)
    plan.append((11,"pay"))
    rows,hashes=[],{}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.chromium) if args.chromium else None)
        page=browser.new_page(viewport={"width":1600,"height":1700},device_scale_factor=1)
        for i,(t,f) in enumerate(plan,1):
            pid=f"P{i:04}"
            if t in (M1,M2):
                row=reuse(pid,t,f)
            elif t==3 and f in ("emp","ovs","pay"):
                row=reuse_style(pid,f)
            else:
                row=generate(page,pid,f,t)
            row["pair_id"]=pid
            for path in compare_pixels(pid,row):
                hashes[path.relative_to(ROOT).as_posix()]=digest(path)
            row["expected_coverage"]=row.get("upstream_expected",{}).get("coverage","full")
            if MAY in row["expected"].values() and "uncertainty" not in row:
                row["uncertainty"]="조건부 항목은 업무 행을 반복 레코드로 채택하는지, 추가 영역을 집계하는지 또는 셀의 열 소속을 어떻게 판독하는지에 의존한다."
            rows.append(row)
        browser.close()
    from report import publish
    publish(rows,hashes)

if __name__=="__main__":
    main()

