"""M1 파일럿 설계(사전 등록 대상). 판독 실행 전에 고정하고 해시를 PREREGISTRATION.md 에 기록한다.

서식 10종: 실제 하나은행 서식(PDF 를 따라 그린 html 서식) 4 + 은행 코드 서식 1 + 정부 문서 5
(정부 문서 중 gov_building_general 은 실제 서식을 따라 그린 것, 나머지는 실제 문서를 본뜬 코드 서식).
"""

# 원천(source)은 두 seed(조건부 필드 포착, G0-d), 후보는 다른 seed 하나 + 변형.
DEFAULT_SEEDS = {'sources': [0, 2], 'candidate': 1}
SEEDS = {
    'hana_official_001': {'sources': [0, 1], 'candidate': 2},   # 상속인 2명 이상이 필요(A6a)
}

FORMS = ['hana_official_001', 'hana_official_058', 'hana_official_049', 'hana_official_199',
         'collateral_agreement', 'building_register', 'corporate_registry',
         'family_relation_certificate', 'gov_building_general', 'health_insurance_qualification']

# ---------------------------------------------------------------------------
# V4 재배치(Q2/Q4)용 의미 구조: 구획 제목(역할) → 필드 키 또는 반복 표.
# 캡션은 원 서식의 항목명. 의미(필드·역할·소속)는 그대로, 모양만 완전히 바꾼다.
# ('table', 묶음, [(열 접미사, 머리글)]) 은 반복 레코드 표.
# ---------------------------------------------------------------------------
SECTIONS = {
    'hana_official_001': [
        ('하나은행 앞 (취급 지점)', [('취급점', '지점(부)')]),
        ('1. 피상속인 (사망자)', [('customer.name', '예금주'), ('customer.birth', '생년월일'), ('사망일자', '사망일자'), ('date', '지급일자')]),
        ('2. 상속재산 (피상속인)', ('table', '지급계좌_목록', [('상품명', '상품명'), ('계좌번호', '계좌번호'), ('금액', '금액')])),
        ('3. 손해담보 확약 및 유의사항', [('기타특약사항', '기타 특약사항')]),
        ('4. 공동상속인 (상속인 전원의 표시)', ('table', '상속인_목록', [('성명', '성명'), ('생년월일', '생년월일'), ('연락처', '연락처')])),
        ('5. 미지급 상속예금 확인', ('table', '미지급계좌_목록', [('상품명', '상품명'), ('계좌번호', '계좌번호'), ('예금잔액', '예금잔액'), ('미지급사유주1', '미지급사유')])),
        ('미지급 확인 (직원 작성용)', [('signer.name', '확인 담당자'), ('signer2.name', '확인 책임자')]),
    ],
    'hana_official_058': [
        ('신청인 정보', [('signer.name', '신청인'), ('company.biz_no', '사업자번호(생년월일)'), ('company.address', '사업장 주소'), ('사업장전화번호', '사업장전화번호')]),
        ('여신 신청 정보', [('대출과목', '대출과목'), ('신청금액', '신청 금액'), ('거치기간', '거치기간(개월)')]),
        ('부채현황', ('table', '부채현황_목록', [('금융기관명', '금융기관명'), ('금액', '금액'), ('담보', '담보'), ('자금용도', '자금용도')])),
        ('담보', [('company.address2', '소재지'), ('종류', '종류'), ('수량', '수량'), ('추정가액', '추정가액'), ('담보제공자', '담보제공자'), ('신청인과의관계', '신청인과의관계')]),
        ('보증인', [('customer.name', '성명'), ('employer.name', '직장명(직위)'), ('차주와의관계', '차주와의관계'), ('실재산', '실재산'), ('나이', '나이'), ('보증종류', '보증종류')]),
        ('통지 연락처', [('customer.phone', '휴대폰번호(취급통지)'), ('customer.email', 'E-mail(취급통지)'), ('customer.phone2', '휴대폰번호(정보통지)'), ('customer.email2', 'E-mail(정보통지)')]),
        ('부동산 담보대출 담보제공자 의사확인', [('설정순위', '설정순위(설정일자)'), ('부동산담보대출접수번호', '접수번호(등기부등본기준)')]),
        ('자동이체 신청서', [('대출금입금계좌', '대출금 입금(실행)계좌'), ('원금및이자자동이체결제계좌', '원(리)금 및 이자 자동이체 결제계좌')]),
        ('작성일', [('date', '작성일')]),
    ],
    'hana_official_049': [
        ('대출신청인 정보', [('고객번호', '고객번호'), ('customer.name', '성명'), ('customer.birth', '생년월일'), ('customer.address', '자택주소'), ('customer.home_phone', '자택전화번호'), ('customer.email', 'E-mail')]),
        ('직장 정보', [('employer.name', '직장명'), ('employer.address', '직장주소'), ('employer.phone', '직장전화번호'), ('근무부서', '근무부서'), ('employer.position', '직위'), ('입사년월', '입사년월')]),
        ('소유재산', [('종류', '종류'), ('평가금액', '평가금액'), ('면적', '면적'), ('company.address', '소재지'), ('소유자명', '소유자명')]),
        ('신청내용', [('date', '대출희망일')]),
        ('서명', [('signer.name', '대출신청인(본인)'), ('signer2.name', '담보제공자(또는 연대보증인)'), ('date2', '작성일자')]),
        ('예금 이관 신청', [('account', '계좌번호'), ('이관희망점', '이관희망점'), ('customer.name2', '예금주')]),
        ('부동산담보대출 담보제공자 의사확인', [('설정순위', '설정순위(설정일자)'), ('접수번호', '접수번호(등기부등본 을구 기준)'), ('signer3.name', '담보제공자(신청인 포함)')]),
        ('대출 통지서비스', [('customer.name3', '신청인')]),
    ],
    'hana_official_199': [
        ('보내는 분 (Applicant)', [('영문', '성명/상호 영문(English)'), ('국문', '성명/상호 국문(Korean)'), ('customer.rrn', '주민(사업자)번호'), ('보내는분계좌번호', '보내는분 계좌번호(A/C NO)')]),
        ('송금 신청 내용', [('과거송금번호', '과거송금번호(EXISTING REF.NO)'), ('통화금액', '송금액 금액(AMOUNT)')]),
        ('결제은행 (Reimbursing Bank)', [('은행코드', '은행코드(SWIFT BIC)'), ('은행명', '은행명(BANK NAME)')]),
        ("받으실분 거래은행 (Beneficiary's Bank)", [('은행명2', '은행명(BANK NAME)'), ('은행코드2', '은행코드(BANK CODE)')]),
        ('받으실분 (Beneficiary)', [('수취인계좌번호', "수취인 계좌번호(BNF's A/C No.)"), ('foreign.name', '성명(Name)'), ('신청인과의관계', '신청인과의 관계')]),
        ('송금 목적', [('송금목적', '송금 목적(PURPOSE OF PAYMENT)'), ('적요', '적요(DETAILS OF PAYMENT)')]),
        ('신청인 확인', [('signer.name', '예금주명(A/C HOLDER NAME)'), ('signer2.name', '신청인(Applicant)'), ('signer3.name', '대리인(Agent)'), ('대리인실명번호', '대리인 실명번호'), ('date', '작성일')]),
        ('자동화기기 외화송금서비스', [('인출계좌번호', '인출계좌번호'), ('신청인과의관계2', '신청인과의 관계'), ('date2', '작성일')]),
        ('사전 송금방식 수입대금 지급', [('사전송금방식국내통관전수입대금을지급', '사전 송금방식 수입대금'), ('대금송금후물품수령예정일', '물품(선적서류) 수령 예정일'), ('signer5.name', '신청인'), ('date3', '작성일')]),
    ],
    'collateral_agreement': [
        ('채권자 겸 근저당권자', [('bank', '은행명'), ('creditor.name', '채권자 겸 근저당권자'), ('creditor.branch', '취급점')]),
        ('근저당권설정자', [('mortgagor.name', '성명'), ('mortgagor.rrn', '실명번호'), ('mortgagor.address', '주소')]),
        ('채무자', [('debtor.name', '성명'), ('debtor.address', '주소')]),
        ('채권 내용', [('rank', '순위'), ('max_amount_korean', '채권최고액(한글)'), ('max_amount', '채권최고액'), ('scope', '피담보채무의 범위'), ('secured_debt', '피담보채무'), ('settlement_type', '결산기 유형'), ('settlement', '결산기')]),
        ('1동의 건물의 표시', [('property.location', '소재지'), ('property.road_address', '도로명주소'), ('property.structure', '구조'), ('property.floors', '층수')]),
        ('전유부분의 건물의 표시', [('property.unit', '건물번호'), ('property.kind', '종류'), ('property.exclusive_area', '전용면적')]),
        ('대지권의 표시', [('property.land_right', '대지권'), ('property.unique_no', '부동산 고유번호')]),
        ('자필기재 및 서명', [('scope_handwritten', '자필기재(피담보채무 범위)'), ('handwritten_confirm', '자필기재(확인)'), ('contract_date', '계약일'), ('signature_debtor', '채무자'), ('signature_mortgagor', '근저당권설정자')]),
    ],
    'building_register': [
        ('건물 표시', [('unique_no', '고유번호'), ('building_name', '명칭'), ('unit_name', '호명칭'), ('site_location', '대지위치'), ('jibun', '지번'), ('road_address', '도로명주소')]),
        ('전유부분', ('table', 'exclusive', [('kind', '구분'), ('floor', '층별'), ('structure', '구조'), ('usage', '용도'), ('area', '면적(㎡)')])),
        ('공용부분', ('table', 'common', [('kind', '구분'), ('floor', '층별'), ('structure', '구조'), ('usage', '용도'), ('area', '면적(㎡)')])),
        ('소유자현황', ('table', 'owners', [('name', '성명(명칭)'), ('rrn', '주민(법인)등록번호'), ('address', '주소'), ('share', '소유권지분'), ('change_date', '변동일'), ('change_cause', '변동원인')])),
        ('공동주택(아파트)가격 (단위 : 원)', ('table', 'house_prices', [('base_date', '기준일'), ('price', '공동주택(아파트)가격')])),
        ('발급', [('confirm_no', '문서확인번호'), ('issue_date', '발급일'), ('issuer', '발급기관'), ('officer', '담당자'), ('officer_phone', '전화')]),
    ],
    'corporate_registry': [
        ('등기 표시', [('reg_no', '등기번호'), ('corp_reg_no', '등록번호'), ('company_name', '상호'), ('head_office', '본점'), ('notice_method', '공고방법')]),
        ('주식 및 자본', [('par_value', '1주의 금액'), ('authorized_shares', '발행할 주식의 총수'), ('issued_shares', '발행주식의 총수'), ('common_shares', '보통주식'), ('capital', '자본금의 액')]),
        ('목적', ('list', 'purposes', '목적')),
        ('임원에 관한 사항', ('table', 'officers', [('position', '직위'), ('name', '성명'), ('rrn', '주민등록번호'), ('appointed', '취임일'), ('appointment_type', '취임구분'), ('registered', '등기일'), ('address', '주소')])),
        ('회사 연혁', [('established', '회사성립연월일'), ('opening_reason', '등기기록의 개설사유'), ('opening_date', '등기기록 개설일')]),
        ('발급', [('jurisdiction', '관할등기소'), ('viewed_at', '열람일시'), ('issue_type', '발급구분'), ('issue_scope', '증명서구분'), ('issue_no', '발행번호')]),
    ],
    'family_relation_certificate': [
        ('증명서', [('cert_type', '증명서 종류'), ('reg_base', '등록기준지')]),
        ('본인', [('self.relation', '구분'), ('self.name', '성명'), ('self.name_hanja', '성명(한자)'), ('self.birth', '출생연월일'), ('self.rrn', '주민등록번호'), ('self.gender', '성별'), ('self.bon', '본')]),
        ('가족', ('table', 'family', [('relation', '구분'), ('name', '성명'), ('name_hanja', '성명(한자)'), ('birth', '출생연월일'), ('rrn', '주민등록번호'), ('gender', '성별'), ('bon', '본')])),
        ('발급', [('issue_date', '발급일'), ('issue_time', '발급시각'), ('issuer', '발급기관'), ('applicant', '신청인'), ('doc_check_no', '문서확인번호')]),
    ],
    'gov_building_general': [
        ('표제부', [('official.name', '명칭'), ('official.address', '대지위치'), ('official.road', '도로명주소'), ('official.structure', '주구조')]),
        ('소유자 현황', [('official.owner', '성명(명칭)')]),
    ],
    'health_insurance_qualification': [
        ('인적사항', [('person.name', '성명'), ('person.rrn', '주민등록번호')]),
        ('자격 득실 내역', ('table', 'rows', [('kind', '가입자구분'), ('workplace', '사업장 명칭'), ('start', '자격취득일'), ('end', '자격상실일')])),
        ('발급', [('issue_no', '발급번호'), ('purpose', '용도'), ('issue_date', '발급일')]),
    ],
}

# ---------------------------------------------------------------------------
# Q3 결함: 유형 → [(서식, 조작 목록)]. 조작은 ops.py 가 원래 렌더 HTML 에 적용.
# label: 'same' 학습 라벨 그대로(렌더만 결함) / 'drop' 조작으로 지운 키를 라벨에서도 뺌(생성기 일관).
# expect: 사전 등록 기대 판정. check ∈ elements/relations/labels/none, detect ∈ yes/no/partial
# ---------------------------------------------------------------------------
DEFECTS = {
    'A1': {'name': '필수 필드 통째 누락(캡션+값)', 'label': 'drop', 'support': '지원',
           'expect': {'check': 'elements', 'detect': 'yes', 'failure': 'missing'},
           'cases': [('building_register', [('delete', 'road_address', ['도로명주소'])]),
                     ('hana_official_058', [('delete', '사업장전화번호', ['사업장전화번호', '( )'])])]},
    'A2a': {'name': '캡션만 남고 값이 렌더에서 빠짐(라벨은 값 유지)', 'label': 'same', 'support': '지원',
            'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'value_missing/extra_annotation'},
            'cases': [('family_relation_certificate', [('blank', 'self.birth')]),
                      ('hana_official_001', [('blank', '사망일자')])]},
    'A2b': {'name': '값은 남고 캡션이 빠짐', 'label': 'same', 'support': '부분',
            'expect': {'check': 'relations', 'detect': 'partial', 'failure': 'unknown/wrong_role (역할 규칙 있는 필드만)'},
            'cases': [('collateral_agreement', [('drop_caption', '실명번호', 0)]),
                      ('hana_official_199', [('drop_caption', '수취인 계좌번호', 0), ("drop_caption", "(BNF's A/C No.)", 0)])]},
    'A3': {'name': '원천에 없는 필드 추가(환각 필드)', 'label': 'same', 'support': '미지원',
           'expect': {'check': 'none', 'detect': 'no', 'failure': '범위 밖 extra 는 보고 경로 없음(D0 미결정)'},
           'cases': [('corporate_registry', [('insert_like', 'head_office', '대표이사 연락처', '010-4821-7733')]),
                     ('health_insurance_qualification', [('insert_like', 'person.rrn', '직장 전화번호', '02-3141-5592')])]},
    'A4': {'name': '범위 필드의 중복 출현', 'label': 'same', 'support': '부분',
           'expect': {'check': 'labels', 'detect': 'partial', 'failure': '새 출현이 별도 ID 로 잡히면 missing_annotation'},
           'cases': [('collateral_agreement', [('insert_like', 'max_amount', '채권최고액', '@value')]),
                     ('corporate_registry', [('insert_like', 'capital', '자본금의 액', '@value')])]},
    'A5': {'name': '두 필드가 한 칸으로 병합', 'label': 'same', 'support': '부분',
           'expect': {'check': 'labels', 'detect': 'yes', 'failure': '두 키 모두 값 불일치(또는 한쪽 빈칸)'},
           'cases': [('family_relation_certificate', [('merge', 'self.birth', 'self.rrn')]),
                     ('hana_official_049', [('merge', 'customer.home_phone', 'employer.phone')])]},
    'A6a': {'name': '반복 레코드 1개가 렌더에서 누락(라벨은 유지)', 'label': 'same', 'support': '지원',
            'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'extra_annotation (레코드 필드 전부)'},
            'cases': [('corporate_registry', [('delete_record', 'officers', 1)]),
                      ('hana_official_001', [('delete_record', '상속인_목록', 1)])]},
    'A6b': {'name': '반복 레코드 1개가 이미지·라벨 양쪽에서 누락', 'label': 'drop', 'support': '미지원',
            'expect': {'check': 'none', 'detect': 'no', 'failure': '신뢰할 개수 제약 없이 원리상 미탐지(spec 공개 한계)'},
            'cases': [('building_register', [('delete_record', 'common', 2)]),
                      ('health_insurance_qualification', [('delete_record', 'rows', 0)])]},
    'A7': {'name': '필드 타입 붕괴(날짜 칸에 금액)', 'label': 'same', 'support': '지원',
           'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'wrong_value_or_binding'},
           'cases': [('hana_official_001', [('set', '사망일자', '45,120,000원')]),
                     ('corporate_registry', [('set', 'established', '금 50,000,000 원')])]},
    'B8': {'name': '역할 맞바꿈(역할 제목 교환)', 'label': 'same', 'support': '지원',
           'expect': {'check': 'relations', 'detect': 'yes', 'failure': 'wrong_role_or_binding'},
           'cases': [('collateral_agreement', [('swap_caption', '근저당권설정자', 0, '채무자', 0)]),
                     ('hana_official_049', [('swap_caption', '대출신청인(본인)', -1, '담보제공자(또는 연대보증인)', -1)])]},
    'B9': {'name': '캡션–값 오결합(같은 줄 값이 한 칸씩 밀림)', 'label': 'same', 'support': '지원',
           'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'wrong_value_or_binding (밀린 키 전부)'},
           'cases': [('building_register', [('rotate', ['unique_no', 'building_name', 'unit_name'])]),
                     ('hana_official_001', [('rotate', ['customer.name', 'customer.birth', '사망일자'])])]},
    'B10': {'name': '표 머리글 교환(열 의미가 틀어짐)', 'label': 'same', 'support': '부분',
            'expect': {'check': 'relations', 'detect': 'partial', 'failure': '열 의미 술어가 없어 미탐지 가능'},
            'cases': [('building_register', [('swap_caption', '층별', 0, '용도', 0)]),
                      ('hana_official_001', [('swap_caption', '생년월일', 1, '연락처', 0)])]},
    'B11': {'name': '레코드 간 값 섞임(두 행의 값 교환)', 'label': 'same', 'support': '지원',
            'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'wrong_value_or_binding (2키)'},
            'cases': [('corporate_registry', [('swap', 'officers.2.name', 'officers.3.name')]),
                      ('family_relation_certificate', [('swap', 'family.0.birth', 'family.1.birth')])]},
    'B12': {'name': '고아 값(소유 구획 제목 제거)', 'label': 'same', 'support': '부분',
            'expect': {'check': 'relations', 'detect': 'partial', 'failure': 'unknown → null (fail 아님)'},
            'cases': [('building_register', [('drop_caption', '소유자현황', 0)]),
                      ('hana_official_058', [('drop_caption', '보증인', 0)])]},
    'B13': {'name': '1:N 왜곡(캡션 하나에 값 둘)', 'label': 'same', 'support': '미지원',
            'expect': {'check': 'labels', 'detect': 'partial', 'failure': '관계로는 미표현. 값 불일치로만 잡힐 수 있음'},
            'cases': [('health_insurance_qualification', [('set', 'person.name', '@value / 김민지')]),
                      ('collateral_agreement', [('set', 'debtor.name', '@value, 이영희')])]},
    'B14': {'name': 'N:1 왜곡(한 값을 두 캡션이 공유: "상동")', 'label': 'same', 'support': '미지원',
            'expect': {'check': 'labels', 'detect': 'partial', 'failure': '관계로는 미표현. 값 불일치로만 잡힘'},
            'cases': [('collateral_agreement', [('set', 'debtor.address', '상동')]),
                      ('hana_official_049', [('set', 'company.address', '자택주소와 같음')])]},
    'B16': {'name': '구획 문맥 이동(레코드가 다른 구획 표로 이동)', 'label': 'same', 'support': '부분',
            'expect': {'check': 'relations', 'detect': 'partial', 'failure': '구획을 target 으로 둔 규칙이 있을 때만 wrong_role'},
            'cases': [('building_register', [('move_record', 'common', 0, 'exclusive')]),
                      ('family_relation_certificate', [('move_record', 'family', 1, 'self')])]},
    'B17': {'name': '한정어 손실(단위 제거)', 'label': 'same', 'support': '미지원',
            'expect': {'check': 'none', 'detect': 'no', 'failure': '한정어가 필드가 아니면 표현 불가'},
            'cases': [('building_register', [('remove_text', '(단위 : 원)'), ('replace_text', '면적(㎡)', '면적')]),
                      ('hana_official_058', [('remove_text', '원 (\\'), ('remove_text', '개월')])]},
    'C20': {'name': '렌더 잘림/가림(HTML 에는 값이 있음)', 'label': 'same', 'support': '지원',
            'expect': {'check': 'elements', 'detect': 'yes', 'failure': 'missing 또는 값 불일치'},
            'cases': [('hana_official_049', [('clip', 'customer.address')]),
                      ('corporate_registry', [('hide', 'head_office')])]},
}

# Q4: V4 재배치 + 결함 (같은 조작을 재배치 HTML 에 적용)
Q4 = [('building_register', 'A1'), ('hana_official_058', 'A1'), ('family_relation_certificate', 'A1'),
      ('health_insurance_qualification', 'A1'),
      ('corporate_registry', 'B11'), ('hana_official_199', 'B11'), ('gov_building_general', 'B11'),
      ('hana_official_001', 'B11'),
      ('collateral_agreement', 'B8'), ('hana_official_049', 'B8')]
Q4_OPS = {  # 재배치 HTML 에서의 조작(캡션은 재배치 캡션)
    ('building_register', 'A1'): [('delete', 'road_address', ['도로명주소'])],
    ('hana_official_058', 'A1'): [('delete', '사업장전화번호', ['사업장전화번호'])],
    ('family_relation_certificate', 'A1'): [('delete', 'self.birth', ['출생연월일'])],
    ('health_insurance_qualification', 'A1'): [('delete', 'person.rrn', ['주민등록번호'])],
    ('corporate_registry', 'B11'): [('swap', 'officers.2.name', 'officers.3.name')],
    ('hana_official_199', 'B11'): [('swap', '보내는분계좌번호', '수취인계좌번호')],
    ('gov_building_general', 'B11'): [('swap', 'official.owner', 'official.name')],
    ('hana_official_001', 'B11'): [('swap', '상속인_목록.0.성명', '상속인_목록.1.성명')],
    ('collateral_agreement', 'B8'): [('swap_caption', '근저당권설정자', 0, '채무자', 0)],
    ('hana_official_049', 'B8'): [('swap_caption', '대출신청인(본인)', 0, '담보제공자(또는 연대보증인)', 0)],
}
Q4_EXPECT = {'A1': DEFECTS['A1']['expect'], 'B11': DEFECTS['B11']['expect'], 'B8': DEFECTS['B8']['expect']}

# 라벨 결함(이미지는 C0 재사용, 판독 추가 없음)
LABEL_DEFECTS = {
    'D21': {'name': '라벨 값 손상 1개', 'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'F1=(n-1)/n'}},
    'D22': {'name': '라벨 ID 교환(두 키의 값 맞바꿈)', 'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'FP+FN 2키'}},
    'D23': {'name': '보이는 값의 라벨 누락 1개', 'expect': {'check': 'labels', 'detect': 'yes', 'failure': 'missing_annotation'}},
}

# 판독 모델: 후보마다 하나를 균형 배정. C0 는 세 모델 모두가 읽는다(판독 잡음).
READER_MODELS = ['opus', 'sonnet', 'haiku']

TASK_SCOPE = ('학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목·레코드 정보 등 문서별 데이터 값. '
              '체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.')

# ---------------------------------------------------------------------------
# 사전 등록: 결함이 닿는 필드(위치 지정 정답). 패턴의 * 는 레코드 번호. 빈 목록 = 범위 안 필드가 바뀌지 않음.
# '탐지' = 기대 검사가 fail/unknown 을 내고 실패·unknown 목록이 이 필드 중 하나 이상을 포함.
# ---------------------------------------------------------------------------
AFFECTED = {
    ('building_register', 'A1'): ['road_address'], ('hana_official_058', 'A1'): ['사업장전화번호'],
    ('family_relation_certificate', 'A2a'): ['self.birth'], ('hana_official_001', 'A2a'): ['사망일자'],
    ('collateral_agreement', 'A2b'): ['mortgagor.rrn'], ('hana_official_199', 'A2b'): ['수취인계좌번호'],
    ('corporate_registry', 'A3'): [], ('health_insurance_qualification', 'A3'): [],
    ('collateral_agreement', 'A4'): ['max_amount'], ('corporate_registry', 'A4'): ['capital'],
    ('family_relation_certificate', 'A5'): ['self.birth', 'self.rrn'],
    ('hana_official_049', 'A5'): ['customer.home_phone', 'employer.phone'],
    ('corporate_registry', 'A6a'): ['officers.1.*'], ('hana_official_001', 'A6a'): ['상속인_목록.1.*'],
    ('building_register', 'A6b'): ['common.2.*'], ('health_insurance_qualification', 'A6b'): ['rows.0.*'],
    ('hana_official_001', 'A7'): ['사망일자'], ('corporate_registry', 'A7'): ['established'],
    ('collateral_agreement', 'B8'): ['mortgagor.*', 'debtor.*'], ('hana_official_049', 'B8'): ['signer.name', 'signer2.name'],
    ('building_register', 'B9'): ['unique_no', 'building_name', 'unit_name'],
    ('hana_official_001', 'B9'): ['customer.name', 'customer.birth', '사망일자'],
    ('building_register', 'B10'): ['exclusive.*.floor', 'exclusive.*.usage'],
    ('hana_official_001', 'B10'): ['상속인_목록.*.생년월일', '상속인_목록.*.연락처'],
    ('corporate_registry', 'B11'): ['officers.2.name', 'officers.3.name'],
    ('family_relation_certificate', 'B11'): ['family.0.birth', 'family.1.birth'],
    ('building_register', 'B12'): ['owners.*'], ('hana_official_058', 'B12'): ['customer.name', 'employer.name'],
    ('health_insurance_qualification', 'B13'): ['person.name'], ('collateral_agreement', 'B13'): ['debtor.name'],
    ('collateral_agreement', 'B14'): ['debtor.address'], ('hana_official_049', 'B14'): ['company.address'],
    ('building_register', 'B16'): ['common.0.*'], ('family_relation_certificate', 'B16'): ['family.1.*'],
    ('building_register', 'B17'): [], ('hana_official_058', 'B17'): [],
    ('hana_official_049', 'C20'): ['customer.address'], ('corporate_registry', 'C20'): ['head_office'],
    # Q4
    ('building_register', 'V4+A1'): ['road_address'], ('hana_official_058', 'V4+A1'): ['사업장전화번호'],
    ('family_relation_certificate', 'V4+A1'): ['self.birth'], ('health_insurance_qualification', 'V4+A1'): ['person.rrn'],
    ('corporate_registry', 'V4+B11'): ['officers.2.name', 'officers.3.name'],
    ('hana_official_199', 'V4+B11'): ['보내는분계좌번호', '수취인계좌번호'],
    ('gov_building_general', 'V4+B11'): ['official.owner', 'official.name'],
    ('hana_official_001', 'V4+B11'): ['상속인_목록.0.성명', '상속인_목록.1.성명'],
    ('collateral_agreement', 'V4+B8'): ['mortgagor.*', 'debtor.*'],
    ('hana_official_049', 'V4+B8'): ['signer.name', 'signer2.name'],
}
