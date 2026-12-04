import json, os
P = r"C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m1_validation_v2\pilot\reads"

class Doc:
    def __init__(self, did, W, H):
        self.did, self.W, self.H = did, W, H
        self.ev = []; self.blocks = []; self.ents = []; self.groups = []; self.recs = []; self.fields = []; self.excl = []; self.unc = []

    def nb(self, b):
        return [round(b[0]/self.W, 4), round(b[1]/self.H, 4), round(b[2]/self.W, 4), round(b[3]/self.H, 4)]

    def e(self, text, box, kind):
        i = "V%d" % (len(self.ev) + 1)
        self.ev.append({"id": i, "page": 1, "bbox": self.nb(box), "text": text, "kind": kind})
        return i

    def block(self, heading, box, parent=None, role=None):
        bid = "B%d" % (len(self.blocks) + 1)
        ids = []
        if heading:
            ids.append(self.e(heading, (box[0] + 20, box[1] + 10, box[0] + 400, box[1] + 55), "heading"))
        ids.append(self.e("구획 테두리 안에 포함된 영역" + (": " + heading if heading else ""), box, "containment"))
        self.blocks.append({"id": bid, "parent_id": parent, "heading": heading, "evidence_ids": ids})
        return bid, ids

    def field(self, bid, bctx, label, lbox, value, vbox, record=None, extra_ctx=(), sem=None, qual=None):
        li = (lbox if isinstance(lbox, str) else self.e(label, lbox, "label")) if (label and lbox) else None
        if label and not lbox: label = None
        if value:
            vi = self.e(value, vbox, "value")
            st = "filled"
        else:
            vi = self.e("", vbox, "empty_slot")
            st = "empty"
        fid = "F%d" % (len(self.fields) + 1)
        quals = []
        if qual:
            quals = [{"text": qual, "evidence_ids": [li]}]
        self.fields.append({
            "id": fid,
            "observation": {
                "label": label, "block_id": bid, "record_id": record,
                "label_evidence_ids": [li] if li else [], "context_evidence_ids": list(bctx) + list(extra_ctx),
                "state": st, "value": value, "value_locations": [{"page": 1, "bbox": self.nb(vbox)}],
                "value_evidence_ids": [vi], "qualifiers": quals, "control": "text", "options": [], "selection": "not_evaluated"},
            "interpretation": {"semantic_name": sem or label, "owner_id": None, "status": "resolved",
                               "basis_evidence_ids": ([li] if li else []) + list(bctx) + list(extra_ctx), "alternatives": [], "reason": "필드 문구와 구획 제목/표 머리글에 근거"}})
        return fid

    def dump(self, n_pages=1, inv=True, interp=True):
        out = {"schema_version": "docgen-image-observation-v1", "document_id": self.did, "document_role": "candidate",
               "page_count": n_pages, "inventory_complete": inv, "interpretation_complete": interp,
               "evidence": self.ev, "blocks": self.blocks, "entities": self.ents, "record_groups": self.groups,
               "records": self.recs, "fields": self.fields, "exclusions": self.excl, "uncertainties": self.unc}
        with open(os.path.join(P, self.did + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print(self.did, len(self.fields))

# ---------------- PY6RA8 ----------------
d = Doc("PY6RA8", 1588, 2246)
L = (118, 340); R = (847, 1075)
LV = (365, 752); RV = (1092, 1482)

def row(bid, bctx, col, label, value, y0, y1):
    lx = L if col == 0 else R
    vx = LV if col == 0 else RV
    return d.field(bid, bctx, label, (lx[0], y0, lx[1], y1), value, (vx[0], y0, vx[1], y1))

d.e("융자상담 및 차입신청서(기업용)", (80, 72, 1508, 150), "heading")
b, c = d.block("신청인 정보", (80, 187, 780, 490))
row(b, c, 0, "신청인", "강순준", 276, 306)
row(b, c, 0, "사업자번호(생년월일)", "261-82-53694", 322, 384)
row(b, c, 0, "사업장 주소", "서울특별시 노원구 한글비석로 388-7, 8층 13호", 398, 462)
b, c = d.block("여신 신청 정보", (808, 187, 1508, 490))
row(b, c, 1, "대출과목", "무역금융", 276, 306)
row(b, c, 1, "신청 금액", "2,810,000", 322, 352)
row(b, c, 1, "거치기간(개월)", "36", 368, 398)

b, c = d.block("부채현황", (80, 519, 1508, 722))
hx = [(107, 520), (521, 898), (899, 1098), (1099, 1481)]
hd = ["금융기관명", "금액", "담보", "자금용도"]
vals = ["하나은행", "6,710,000", "", "급여 수령"]
gh = [d.e(h, (x[0], 601, x[1], 648), "table_header") for h, x in zip(hd, hx)]
d.groups.append({"id": "G1", "block_id": b, "headers": hd, "evidence_ids": gh})
rb = d.e("부채현황 표의 데이터 행 1개", (107, 650, 1481, 698), "containment")
d.recs.append({"id": "R1", "group_id": "G1", "evidence_ids": [rb], "status": "resolved"})
for h, x, v, hi in zip(hd, hx, vals, gh):
    d.field(b, c, h, x and (x[0], 601, x[1], 648), v, (x[0], 650, x[1], 698), record="R1", extra_ctx=[hi, rb], sem="부채현황 " + h)

b, c = d.block("담보", (80, 751, 780, 1158))
row(b, c, 0, "소재지", "서울특별시 노원구 한글비석로 388-7, 8층 13호", 840, 902)
row(b, c, 0, "종류", "하나 정기예금", 918, 948)
row(b, c, 0, "수량", "36", 964, 994)
row(b, c, 0, "추정가액", "33,860,000", 1010, 1040)
row(b, c, 0, "담보제공자", "", 1056, 1086)
row(b, c, 0, "신청인과의관계", "", 1100, 1130)
b, c = d.block("보증인", (808, 751, 1508, 1158))
row(b, c, 1, "성명", "강순준", 840, 870)
row(b, c, 1, "직장명(직위)", "(주)케이소프트", 886, 916)
row(b, c, 1, "차주와의관계", "", 932, 962)
row(b, c, 1, "실재산", "", 976, 1006)
row(b, c, 1, "나이", "", 1020, 1050)
row(b, c, 1, "보증종류", "", 1064, 1094)

b, c = d.block("통지 연락처", (80, 1187, 780, 1535))
row(b, c, 0, "휴대폰번호(취급통지)", "010-7321-8870", 1276, 1338)
row(b, c, 0, "E-mail(취급통지)", "soonjun606@gmail.com", 1354, 1384)
row(b, c, 0, "휴대폰번호(정보통지)", "010-7321-8870", 1384, 1446)
row(b, c, 0, "E-mail(정보통지)", "soonjun606@gmail.com", 1476, 1506)
b, c = d.block("부동산 담보대출 담보제공자 의사확인", (808, 1187, 1508, 1535))
row(b, c, 1, "설정순위(설정일자)", "", 1276, 1306)
row(b, c, 1, "접수번호(등기부등본기준)", "235-685187-65647", 1320, 1382)

b, c = d.block("자동이체 신청서", (80, 1565, 780, 1820))
row(b, c, 0, "대출금 입금(실행)계좌", "863-249344-08601", 1654, 1716)
row(b, c, 0, "원(리)금 및 이자 자동이체 결제계좌", "7,260,000", 1730, 1792)
b, c = d.block("작성일", (808, 1565, 1508, 1820))
row(b, c, 1, "작성일", "2025년 5월 19일", 1654, 1684)

d.excl.append({"evidence_ids": [d.e("재배치 사본 · 합성 데이터", (1276, 1855, 1508, 1885), "label")], "reason": "서식 하단 안내 문구, 데이터 값 아님"})
d.unc.append({"affected_ids": [d.fields[-2]["id"]], "reason": "자동이체 결제계좌 칸에 계좌번호 형태가 아닌 금액형 값 7,260,000이 표시됨; 그대로 전사", "alternatives": []})
d.dump()
