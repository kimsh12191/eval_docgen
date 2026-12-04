import json
W=r"C:/Users/hanati/Desktop/김수현/개발/docgen_eval/html_docgen_eval/experiments/EVALUATION/m1_validation_20261203/align/auto_transfer_application/"
regions=[
("H0",None,"헤더 / 수신처 및 신청구분 줄"),
("H1",None,"1. 수납기관 및 요금정보"),
("H2",None,"2. 신청고객 기본사항"),
("H3",None,"3. 출금이체 신청내용 (신청고객 기재란)"),
("H4",None,"4. 개인정보 수집·이용 및 제3자 제공 동의"),
("H5",None,"신청 문장 / 신청일 / 서명란"),
("H6",None,"은행 사용란 (고객은 기재하지 마십시오)"),
]
# (id, region, label, ctx, key, snippet, kind)
F=[
("bank","H0","(로고 옆 은행명)",[],"bank","데이터 슬롯: 은행 로고 옆 텍스트"),
("biller.name","H0","(수신처) ... 앞",[],"biller.name","<b><span data-field=biller.name>"),
("branch","H0","취급점",[],"branch",None),
("kind","H0","신청구분",[],"kind","체크박스 그룹"),
("biller.fee_type","H1","요금종류",["1. 수납기관 및 요금정보"],"biller.fee_type",None),
("target","H1","이체대상",["1. 수납기관 및 요금정보"],"target","체크박스 그룹"),
("loan_product","H1","대출상품명",["1. 수납기관 및 요금정보"],"loan_product",None),
("loan_account","H1","납부자번호 (대출계좌번호)",["1. 수납기관 및 요금정보"],"loan_account",None),
("applicant.name","H2","신청인(납부자)",["2. 신청고객 기본사항"],"applicant.name",None),
("applicant.birth","H2","생년월일",["2. 신청고객 기본사항"],"applicant.birth",None),
("applicant.phone","H2","연 락 처",["2. 신청고객 기본사항"],"applicant.phone",None),
("applicant.address","H2","주 소",["2. 신청고객 기본사항"],"applicant.address",None),
("debit.bank","H3","출금은행",["3. 출금이체 신청내용"],"debit.bank",None),
("debit.account","H3","출금계좌번호",["3. 출금이체 신청내용"],"debit.account",None),
("debit.holder","H3","예 금 주",["3. 출금이체 신청내용"],"debit.holder",None),
("debit.holder_birth","H3","예금주 생년월일",["3. 출금이체 신청내용"],"debit.holder_birth","값은 span.corr 래퍼(정정 표기용) 안에 있음; 정정 요소 없음"),
("debit.holder_phone","H3","예금주 휴대전화",["3. 출금이체 신청내용"],"debit.holder_phone",None),
("relation","H3","신청인과 예금주와의 관계",["3. 출금이체 신청내용"],"relation","체크박스 그룹"),
("transfer_day","H3","출 금 일",["3. 출금이체 신청내용"],"transfer_day",None),
("start_month","H3","이체개시",["3. 출금이체 신청내용"],"start_month",None),
("amount","H3","출금금액",["3. 출금이체 신청내용"],"amount",None),
("privacy_consent","H4","동의 여부 - 개인정보 수집·이용",["4. 개인정보 수집·이용 및 제3자 제공 동의"],"privacy_consent","체크박스 그룹"),
("third_party_consent","H4","동의 여부 - 제3자 제공",["4. 개인정보 수집·이용 및 제3자 제공 동의"],"third_party_consent","체크박스 그룹"),
("apply_date","H5","(라벨 없음, 신청문장 아래 중앙 날짜)",[],"apply_date",None),
("signature","H5","신청인 (서명 또는 인)",["신청 문장/서명란"],"signature","data-mark seal.applicant/sign.applicant는 도장/서명 마크 훅"),
("holder_signature","H5","예금주 (서명 또는 인)",["신청 문장/서명란"],"holder_signature","data-mark seal.holder/sign.holder 도장/서명 마크 훅"),
]
fields=[]
for i,(k,r,l,c,key,note) in enumerate(F,1):
    conf=[]
    if k=="debit.holder_birth": pass
    fields.append({"id":f"HF{i}","region_id":r,"display_label":l,"display_context":c,"header_path":[],"repeat_path":None,
      "declared_key":key,"declared_value":None,"binding_status":"explicit",
      "code_refs":[{"file":"generated.html","selector":f"[data-field='{key}']","snippet":f"class=fv data-field={key}"}],
      "conflicts":conf,"visibility_status":"requires_render",
      "notes":note})
for f in fields:
    if f["notes"] is None: del f["notes"]
# in this template, role keys vs display: applicant.* in section 2 (신청인), debit.holder* in section 3 (예금주): consistent
out={"schema_version":"docgen-html-analysis-v1","document_id":"auto_transfer_application(generated.html)","complete":True,
"regions":[{"id":i,"parent_id":p,"display_heading":h,"code_refs":[]} for i,p,h in regions],
"fields":fields,
"unresolved":[
 "값은 예시 값(예: 박찬연)으로 렌더되며 데이터 바인딩 정의/주입 데이터가 제공되지 않음: 모든 declared_value는 null",
 "체크박스 그룹(kind, target, relation, privacy_consent, third_party_consent)은 data-field는 있으나 선택 상태는 task 범위 밖",
 "은행 로고/서식코드/결재란/은행 사용란/도장·서명 마크(data-mark)는 정적 마크 훅이며 값 슬롯이 아님",
 "debit.holder_birth는 span.corr 래퍼 내 슬롯: 렌더 시 정정 표기 여부는 렌더 확인 필요",
 "화면 문구와 코드 키 사이의 역할 충돌 없음: 구획 2 라벨은 applicant.*, 구획 3 예금주 라벨은 debit.holder*",
 "CSS 숨김/잘림 여부는 이 정적 분석에서 확정하지 않음"]}
json.dump(out,open(W+"html_analysis.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
