"""Rebuild M2 page pairs from the checked-in print masters. Run from any directory."""

from dataclasses import dataclass
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil

from bs4 import BeautifulSoup
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from table_edits import account_edits, resize_edits, apply_account, resize_tax, add_tax_periods

ROOT = Path(__file__).resolve().parents[1]
MASTERS = ROOT.parent / "m1_controlled_v41" / "review"
FORMS = {
    "F14L": ("부가가치세 과세표준증명 · 6개 과세기간", 1),
    "F14": ("부가가치세 과세표준증명", 1),
    "F17": ("상속예금 명의변경(지급) 의뢰서", 2),
    "F19": ("일반건축물대장(갑)", 1),
    "F20": ("퇴직소득 원천징수영수증", 1),
}


@dataclass
class Case:
    pair_id: str
    form: str
    family: str
    region: str
    box: tuple
    finding: str
    a: str
    b: str
    ops: tuple


def path(old, new):
    return ("path", old, new)


def move(label, dx=0, dy=0):
    return ("move", label, dx, dy)


def case(pair_id, form, family, region, box, finding, a, b, *ops):
    return Case(pair_id, form, family, region, box, finding, a, b, ops)


tax = (52, 282, 542, 404)
sign = (40, 432, 555, 616)
prop = (52, 139, 785, 273)
owners = (52, 270, 785, 416)
resident = (371, 48, 535, 114)
tenure = (28, 235, 537, 392)
country = "M417.735 85.466L417.735 99.132"
code = "M507.927 85.466L507.927 99.132"
cases = [
    case("P0026","F20", "regularize_merge", "거주지국·코드 기입행", resident,
         "위아래의 2열 양식을 적용해 거주지국과 코드 각각의 별도 기입칸을 라벨 칸과 합쳤다. 4칸이 2칸이 된다.",
         "stable", "down", path(country, None), path(code, None)),
    case("P0013","F20", "partial_merge", "거주지국 코드", resident,
         "거주지국 기입칸은 살렸지만 코드 기입칸은 오른쪽 라벨과 합쳐졌다.",
         "stable", "down", path(code, None)),
    case("P0016","F20", "label_position", "근속연수 날짜 열", tenure,
         "퇴사일과 지급일의 머리글(항목 번호 포함)을 맞바꿨다. 날짜 열 수는 그대로다.",
         "down", "stable", ("swap_groups", 218, 261, 264, 308, 337, 349)),
    case("P0009","F14", "header_scope", "매출과세표준 2단 머리글", tax,
         "면세분 열이 납부할 세액 제목 아래로 들어간다. 본문과 금액을 그대로 두고 상위 머리글의 범위만 옮겼다.",
         "inspect", "down",
         path("M349.852 334.075L349.852 611.331","M349.852 304.707L349.852 611.331"),
         path("M435.966 304.707L435.966 611.331","M435.966 334.075L435.966 611.331"),
         path("M57.569 334.075L436.205 334.075","M57.569 334.075L536.831 334.075"),
         move("매출과세표준",-42),move("납부할 세액",-38,-14),move("(환급받을 세액)",-38,-20)),
    case("P0012","F14", "label_position", "매출과세표준 하위 열", tax,
         "과세분과 면세분 머리글을 서로의 열 중앙으로 옮겼다. 상위 제목·구획은 같다.",
         "down", "stable", move("과세분",87), move("면세분",-87)),
    case("P0027","F14", "period_merge", "과세기간 시작·종료", (52,282,542,617),
         "기간은 한 칸에 쓰는 서식처럼 시작일과 종료일 사이의 세로 경계를 없앴다. 두 날짜와 하위 라벨은 남는다.",
         "stable", "down", path("M122.094 334.075L122.094 611.331",None)),
    case("P0021","F14", "header_split", "매출과세표준 상위 제목", tax,
         "하위 금액 열의 선을 상위 제목까지 올려 계 열 위에 별도 빈 머리칸이 생겼다.",
         "stable", "down", path("M263.858 334.075L263.858 611.331","M263.858 304.707L263.858 611.331")),
    case("P0010","F17", "signature_scope", "미지급 계좌별 상속인 확인", sign,
         "첫 두 계좌가 한 서명란을 공유한다. 서명 안내는 공유 칸의 중앙에 한 번만 인쇄된다.",
         "inspect", "down", ("signature",2)),
    case("P0011","F17", "signature_scope", "미지급 계좌별 상속인 확인", sign,
         "계좌 다섯 행의 개별 확인을 하나의 일괄 서명란으로 조판했다.",
         "inspect", "down", ("signature",5)),
    case("P0025","F17", "label_position", "직원 확인 담당자·책임자", (40,627,555,683),
         "직원 확인란의 담당자와 책임자 라벨 위치가 뒤바뀐다. 각각의 기명 공간은 원래 자리에 있다.",
         "down","stable",move("확인 담당자",218),move("확인 책임자",-218)),
    case("P0015","F19", "regularize_split", "건축선 후퇴거리", prop,
         "윗행의 구역·층수 열 경계를 맨 아래까지 연장해 후퇴거리 입력란의 단위 m가 별도 칸에 남는다.",
         "stable","down",path("M635.665 164.072L635.665 243.589","M635.665 164.072L635.665 270.095")),
    case("P0019","F19", "regularize_split", "부속건축물·후퇴거리", prop,
         "부속건축물의 동·면적 구획까지 맨 아래 행에 복제해 후퇴거리 한 칸을 세 칸으로 나눴다.",
         "stable","down",path("M635.665 164.072L635.665 243.589","M635.665 164.072L635.665 270.095"),
         path("M706.507 218.043L706.507 243.589","M706.507 218.043L706.507 270.095")),
    case("P0002","F19", "row_regularize", "소유자 주소", owners,
         "첫 번째 소유자의 두 줄짜리 주소 칸에 왼쪽 건축물 목록의 행 경계를 관통시켰다.",
         "stable","down",path("M57.897 354.649L514.237 354.649","M57.897 354.649L660.837 354.649")),
    case("P0008","F19", "row_regularize", "소유자 주소", owners,
         "두 소유자 행 모두에 왼쪽 목록의 수평선을 이어 주소 입력칸이 각각 둘로 나뉜다.",
         "stable","down",path("M57.897 354.649L514.237 354.649","M57.897 354.649L660.837 354.649"),
         path("M57.897 394.348L514.237 394.348","M57.897 394.348L660.837 394.348")),
]
for form, region, box, identity_id, translation_id in [
    ("F14","매출과세표준",tax,"P0020","P0001"),
    ("F17","미지급 계좌별 상속인 확인",sign,"P0004","P0005"),
    ("F19","건물 기본정보",prop,"P0018","P0022"),
    ("F20","거주 구분",resident,"P0007","P0024"),
]:
    cases.append(case(identity_id,form,"identity",region,box,"기준 페이지와 동일하다.","stable","stable",("identity",)))
    cases.append(case(translation_id,form,"translation",region,box,"페이지의 인쇄 영역을 통째로 옮겼다. 표 안의 상대 배치와 구획은 같다.","stable","stable",("translation",)))


def add_series():
    account_groups = [
        ("split",33,"상속인 확인란","자필기재와 인·서명을 별도 칸으로 분할"),
        ("merge",36,"계좌 식별란","상품명과 계좌번호를 한 칸으로 병합"),
        ("move",39,"계좌번호 칸","계좌번호 칸과 상품명 칸의 폭·내용을 함께 옮겨 순서 교환"),
    ]
    for kind,first_id,region,detail in account_groups:
        for offset,rows in enumerate([(1,),(1,3),(1,2,3)]):
            edits=account_edits(kind,rows)
            selected="·".join(map(str,rows))
            cases.append(case(f"P{first_id+offset:04d}","F17","cell_"+kind,region,sign,
                f"미지급 계좌 {selected}행에서 {detail}. 대상 {len(rows)}곳.",
                "stable","diagnostic" if kind=="move" else "down",("table_edits",edits)))

    body=(52,282,542,617)
    cases.append(case("P0052","F14L","column_resize","과세기간·매출 합계 열",body,
        "두 날짜 열의 폭을 64·67pt에서 38·39pt로 줄이고 매출 합계 열은 75pt에서 129pt로 넓혔다. 기간과 금액 머리글의 비례가 달라진다.",
        "inspect","stable",("table_edits",resize_edits("column",[(1,-26),(2,-28),(3,54)]))))
    cases.append(case("P0053","F14L","row_resize","첫 과세기간과 빈 명세 행",body,
        "첫 과세기간이 두 행 높이(약 60pt)를 차지하고 맨 아래 빈 두 행은 각각 절반 높이(약 15pt)로 줄었다.",
        "stable","stable",("table_edits",resize_edits("row",[(1,30),(7,-15)]))))
    cases.append(case("P0048","F14L","identity","과세기간 명세",body,
                      "6개 과세기간을 기입한 동일 서식이다.","stable","stable",("identity",)))
    for pid,edits,detail in [
        ("P0049",account_edits("split",[1,3])+account_edits("merge",[1,2]),
         "1·3행의 서명란을 분할하고 1·2행의 상품명·계좌번호를 병합했다. 전체 셀 수는 같지만 네 곳의 구획이 달라졌다."),
        ("P0050",account_edits("move",[1,3])+account_edits("merge",[2])+account_edits("split",[1,2,3]),
         "1·3행은 상품명과 계좌번호 칸의 위치를 교환하고 2행은 두 칸을 합쳤다. 세 행 모두 서명란을 분할했다."),
    ]:
        cases.append(case(pid,"F17","mixed_cells","미지급 계좌 명세",sign,detail,
                          "stable","down",("table_edits",edits)))


add_series()


def svg_path(page, old, new):
    hits = page.svg.find_all("path", d=old)
    assert hits, old
    for hit in hits:
        if new is None:
            hit.decompose()
        else:
            hit["d"] = new


def coordinate(tag, axis):
    return float(re.search(rf"{axis}:([\d.-]+)px",tag["style"])[1]) * .75


def shift(tag, dx, dy):
    for axis, delta in (("left",dx),("top",dy)):
        pos = (coordinate(tag,axis) + delta) / .75
        tag["style"] = re.sub(rf"{axis}:[\d.-]+px",f"{axis}:{pos:.4f}px",tag["style"])


def apply(doc, page, op):
    labels = page.select(".printed")
    kind, *args = op
    if kind == "table_edits":
        edits, = args
        if edits[0]["kind"].endswith("_resize"):
            resize_tax(page,edits,coordinate,shift)
        else:
            for edit in edits:
                apply_account(doc,page,edit,shift)
    elif kind == "path":
        svg_path(page,*args)
    elif kind == "move":
        label, dx, dy = args
        hits = [tag for tag in labels if tag.get_text(strip=True)==label]
        assert len(hits)==1, label
        shift(hits[0],dx,dy)
    elif kind == "swap_groups":
        lo, hi, lo2, hi2, top, bottom = args
        groups = [[tag for tag in labels if left<=coordinate(tag,"left")<right and top<=coordinate(tag,"top")<bottom]
                  for left,right in [(lo,hi),(lo2,hi2)]]
        assert all(len(g)==2 for g in groups)
        for group,delta in zip(groups,(lo2-lo,lo-lo2)):
            for tag in group:
                shift(tag,delta,0)
    elif kind == "signature":
        count, = args
        for y in ("507.45","530.128","552.805","575.482")[:count-1]:
            svg_path(page,f"M431.575 {y}L550.63 {y}",None)
        tags=[t for t in labels if "자필기재" in t.get_text() and 485<coordinate(t,"top")<595 and coordinate(t,"left")>430]
        assert len(tags)==5
        shift(tags[0],0,(coordinate(tags[count-1],"top")-coordinate(tags[0],"top"))/2)
        for tag in tags[1:count]:
            tag.decompose()
    elif kind == "unbox":
        removed=0
        for node in list(page.svg.select("path")):
            numbers=re.fullmatch(r"M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)",node["d"])
            if numbers:
                x,y,x2,y2=map(float,numbers.groups())
                if min(x,x2)>375 and max(x,x2)<531 and min(y,y2)>53 and max(y,y2)<110:
                    node.decompose()
                    removed+=1
        assert removed==15,removed
    elif kind == "translation":
        wrapper=doc.new_tag("div",style="position:absolute;inset:0;transform:translate(6px,4px)")
        for child in list(page.contents):
            wrapper.append(child.extract())
        page.append(wrapper)
    else:
        assert kind=="identity"


def save(name, value):
    target=ROOT/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(value,encoding="utf-8")


def render(browser_page, html, folder):
    folder.mkdir(parents=True,exist_ok=True)
    browser_page.goto(html.as_uri())
    browser_page.evaluate("document.fonts.ready")
    for number, section in enumerate(browser_page.locator(".page").all(), 1):
        section.screenshot(path=str(folder/f"p{number:02d}.png"), animations="disabled")


def build(executable):
    forms={}
    for form,(title,number) in FORMS.items():
        source=MASTERS/"html"/f"{form.removesuffix('L')}.html"
        doc=BeautifulSoup(source.read_text(encoding="utf-8"),"html.parser")
        pages=doc.select(".page")
        target=pages[number-1]
        def value(text,x,y):
            tag=doc.new_tag("span",attrs={"class":"printed",
                            "style":f"left:{x/.75}px;top:{y/.75}px;font-size:9.5px;color:#14284b"})
            tag.string=text
            target.append(tag)
        if form=="F19":
            for y,floor,use,area in [(341,"1층","소매점","83.2"),(361,"2층","사무소","79.4"),(382,"3층","사무소","79.4")]:
                for x,v in [(110,floor),(159,"철근콘크리트"),(257,use),(342,area)]:
                    value(v,x,y)
            for x,y,v in [(520,341,"수원시 영통구"),(520,360,"매탄로 12"),(669,350,"1/2"),
                          (419,381,"김지윤"),(520,381,"수원시 팔달구"),(520,399,"인계로 24"),(669,389,"1/2")]:
                value(v,x,y)
        if form=="F17":
            for i,reason in enumerate(["01 연결계좌 미해지","02 여신 미정리","05 상속인 요청"]):
                field=target.select_one(f'[data-field="미지급계좌_목록.{i}.미지급사유주1"]')
                field.string=reason
                box=field.find_parent(class_="ov")
                box["style"]=re.sub(r"font-size:[\d.]+px","font-size:14px",box["style"])
        if form in {"F14","F14L"}:
            # Place the existing synthetic values inside their printed columns.
            for field,dx in [("official.period_end",-60),("official.sales",-70)]:
                shift(target.select_one(f'[data-field="{field}"]').parent,dx,0)
        if form=="F14L":
            add_tax_periods(doc,target)
        save(f"review/html/{form}.html",str(doc))
        forms[form]={"title":title,"source_page":number,"page_count":len(pages),"master":source.relative_to(ROOT.parent.parent).as_posix(),
                     "sha256":hashlib.sha256(source.read_bytes()).hexdigest()}
    shutil.copytree(MASTERS/"fonts",ROOT/"review/fonts",dirs_exist_ok=True)

    order=cases.copy()
    order.extend([
        case("P0029","F20","unboxed_kv","거주 구분의 무테 키·값 목록",resident,
             "상단 분류표가 라벨·선택 문구의 위치를 보존한 무테 목록이 되었다. 영역이 대응되고 후보를 비격자로 읽으면 B는 representation_changed이다. 영역 미검출은 따로 기록한다.",
             "stable","representation_changed",("unbox",)),
    ])
    records=[]
    hashes={}
    smoke={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=executable)
        page=browser.new_page(viewport={"width":1500,"height":1300},device_scale_factor=2)
        cache={}
        for c in sorted(order,key=lambda c: c.pair_id):
            pid=c.pair_id
            number=FORMS[c.form][1]
            src,gen=[ROOT/side/pid/f"p{number:02d}.png" for side in ("src","gen")]
            master=ROOT/"review/html"/f"{c.form}.html"
            if c.form not in cache:
                render(page,master,src.parent)
                cache[c.form]=src.parent
            else:
                src.parent.mkdir(parents=True,exist_ok=True)
                shutil.copytree(cache[c.form],src.parent,dirs_exist_ok=True)
            doc=BeautifulSoup(master.read_text(encoding="utf-8"),"html.parser")
            target=doc.select(".page")[number-1]
            for op in c.ops:
                apply(doc,target,op)
            html=ROOT/"review/html"/f"{pid}.html"
            save(html.relative_to(ROOT),str(doc))
            render(page,html,gen.parent)
            with Image.open(src) as a, Image.open(gen) as b:
                assert a.size==b.size
                diff=ImageChops.difference(a.convert("RGB"),b.convert("RGB")).getbbox()
                assert bool(diff)==(c.family!="identity"),pid
                view=list(map(float,target.svg["viewbox"].split()[2:]))
                roi=[round(v*a.size[j%2]/view[j%2]) for j,v in enumerate(c.box)]
                if diff and c.family != "translation":
                    assert all([roi[0]-2<=diff[0],roi[1]-2<=diff[1],roi[2]+2>=diff[2],roi[3]+2>=diff[3]]),(pid,roi,diff)
            records.append(dict(id=pid,form=c.form,family=c.family,region=c.region,roi_px=roi,target_page=number,page_count=forms[c.form]["page_count"],
                                expected_change=c.finding,A=c.a,B=c.b,coverage="full",scope="target_region"))
            if c.ops[0][0]=="table_edits":
                edits=c.ops[0][1]
                records[-1]["edits"]=edits
                records[-1]["target_count"]=sum(e.get("role")!="compensation" for e in edits)
            for n in range(1,forms[c.form]["page_count"]+1):
                files=[folder/f"p{n:02d}.png" for folder in (src.parent,gen.parent)]
                digests=[hashlib.sha256(file.read_bytes()).hexdigest() for file in files]
                if n!=number:
                    assert digests[0]==digests[1],(pid,n)
                hashes.update({file.relative_to(ROOT).as_posix():digest for file,digest in zip(files,digests)})
            smoke.setdefault(c.family,pid)
        browser.close()
    # The existing generation task supplied and returned the first printed page.
    natural=ROOT.parent/"paired/v9/gov_withholding"
    source_box=(1018,137,1435,384)
    samples=[
        ("opus",(1090,120,1509,528),"natural_geometry","외국인단일세율 등 긴 라벨 행의 꺾인 경계를 보통 행과 일직선으로 정렬했다. 코드 행의 네 칸은 남지만 빈 기입 폭이 좁아진다.","diagnostic","full"),
        ("sonnet",(1029,124,1442,642),"natural_merge","거주지국과 국적 행의 오른쪽 코드 전용 기입칸이 각각 사라졌다. 긴 라벨도 공통 열 폭에서 줄바꿈된다.","down","full"),
        ("haiku",(1019,136,1438,486),"natural_overlap","공통 열로 좁힌 긴 라벨이 여러 줄로 흐르며 하단에 다음 표의 가로선이 겹친다. 겹친 행의 구획은 방향 판정을 보류한다.","inspect","inspect"),
    ]
    forms["G01"]={"title":"근로소득 원천징수영수증","source_page":1,"page_count":1,"master":"datasets/paired/v9/gov_withholding/example_x2.png"}
    for n,(model,box,family,finding,b,coverage) in enumerate(samples,30):
        pid=f"P{n:04d}"
        origins={}
        for side,filename,rect in [("src","example_x2.png",source_box),("gen",f"gen_{model}_x2.png",box)]:
            input_path=natural/filename
            output=ROOT/side/pid/"p01.png"
            output.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(input_path,output)
            hashes[output.relative_to(ROOT).as_posix()]=hashlib.sha256(output.read_bytes()).hexdigest()
            origins[side]={"file":input_path.relative_to(ROOT.parent.parent).as_posix(),"box":rect,
                                "sha256":hashlib.sha256(input_path.read_bytes()).hexdigest()}
        records.append(dict(id=pid,form="G01",family=family,region="소득자 구분·코드 표",roi_px=None,
                            expected_change=finding,A="inspect",B=b,coverage=coverage,scope="target_region",target_page=1,page_count=1,
                            origins=origins))
        smoke[family]=pid

    records.sort(key=lambda r:r["id"])
    baselines={r["form"]:r["id"] for r in records if r["family"]=="identity"}
    events={"regularize_merge":"merge","partial_merge":"merge","period_merge":"merge",
            "signature_scope":"merge","row_regularize":"split","regularize_split":"split",
            "header_split":"split","header_scope":"repartition","unboxed_kv":"representation_changed",
            "natural_merge":"merge","cell_split":"split","cell_merge":"merge",
            "cell_move":"cell_relocation","mixed_cells":"multiple"}
    for r in records:
        r["identity_pair"]=baselines.get(r["form"])
        r["expected_event"]=events.get(r["family"],"none" if r["B"]=="stable" else "inspect")
    save("ground_truth/forms.json",json.dumps(forms,ensure_ascii=False,indent=2))
    save("ground_truth/expected.jsonl","".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records))
    save("sha256.json",json.dumps(hashes,indent=2))
    save("subsets/cell_size_series.txt","".join(r["id"]+"\n" for r in records if r.get("edits") or r["id"]=="P0048"))
    save("subsets/smoke.txt","\n".join(sorted(smoke.values()))+"\n")
    template=(ROOT/"review/comparison.template.html").read_text(encoding="utf-8")
    save("comparison.html",template.replace("__PAIRS__",json.dumps(records,ensure_ascii=False)))
    print(f"{len(records)} pairs, {len(smoke)} families")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--chromium")
    build(parser.parse_args().chromium)
