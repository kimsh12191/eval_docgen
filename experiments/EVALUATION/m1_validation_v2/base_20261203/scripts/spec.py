"""실험 설계(사전 등록 대상): 서식, 범위, 역할, 결함 주입 정의.
이 파일의 내용은 판독 실행 전에 고정한다. PREREGISTRATION.md 에 해시를 기록한다."""

SOURCE_SEED = 0       # 원천(source) = seed 0 렌더
CANDIDATE_SEED = 1    # 후보(candidate) = seed 1 렌더 + 변형 (값은 원천과 달라도 된다: M1 은 값/개수를 고정하지 않음)

# Layer A 오라클 계약의 범위(필드 ID = docgen data-field 키), kind, 역할(role_of 대상)
FORMS = {
    'power_of_attorney': {
        'fields': {
            'agent.name': 'text', 'agent.birth': 'text', 'agent.relation': 'text', 'agent.phone': 'identifier',
            'agent.address': 'text', 'tasks.0': 'text', 'period': 'text', 'grant_date': 'text',
            'grantor.name': 'text', 'grantor.ceo': 'text', 'grantor.biz_no': 'identifier',
            'grantor.corp_reg_no': 'identifier', 'grantor.address': 'text', 'grantor.phone': 'identifier',
            'attachment': 'text', 'recipient': 'text'},
        'roles': {'agent': 'agent', 'grantor': 'grantor'},
        'E1': ['agent.birth'],
        'E2': ['agent.birth', 'agent.relation', 'grantor.corp_reg_no', 'grantor.phone', 'period'],
        'R1': [('agent.phone', 'grantor.phone')],
        'R2': {'kind': 'heading_swap', 'swap_roles': ['agent', 'grantor']},
    },
    'auto_transfer_application': {
        'fields': {
            'biller.name': 'text', 'branch': 'text', 'biller.fee_type': 'text', 'loan_product': 'text',
            'loan_account': 'identifier', 'applicant.name': 'text', 'applicant.birth': 'text',
            'applicant.phone': 'identifier', 'applicant.address': 'text', 'debit.bank': 'text',
            'debit.account': 'identifier', 'debit.holder': 'text', 'debit.holder_birth': 'text',
            'debit.holder_phone': 'identifier', 'transfer_day': 'text', 'start_month': 'text',
            'amount': 'text', 'apply_date': 'text', 'signature': 'text', 'holder_signature': 'text'},
        'roles': {'applicant': 'applicant', 'signature': 'applicant', 'debit.holder': 'holder',
                  'debit.holder_birth': 'holder', 'debit.holder_phone': 'holder', 'holder_signature': 'holder'},
        'E1': ['applicant.birth'],
        'E2': ['applicant.birth', 'debit.holder_phone', 'loan_product', 'start_month', 'applicant.address',
               'holder_signature'],
        'R1': [('loan_account', 'debit.account')],
        # 신청인=예금주(같은 사람)라 사람 역할 교환은 값이 같아 보이지 않는다. 계좌 역할 교환 3쌍으로 정의.
        'R2': {'kind': 'value_swap', 'pairs': [('loan_account', 'debit.account'), ('loan_product', 'debit.bank'),
                                               ('applicant.birth', 'debit.holder_birth')]},
    },
    'commercial_invoice': {
        'fields': {
            'shipper.name': 'text', 'shipper.address': 'text', 'invoice_no': 'identifier', 'invoice_date': 'text',
            'consignee.name': 'text', 'consignee.address': 'text', 'notify': 'text', 'terms.delivery': 'text',
            'terms.payment': 'text', 'origin': 'text', 'contract_no': 'identifier', 'port_of_loading': 'text',
            'final_destination': 'text', 'carrier': 'text', 'sailing_date': 'text', 'marks': 'text',
            'items.*.description': 'text', 'items.*.model': 'identifier', 'items.*.quantity': 'text',
            'items.*.unit_price': 'text', 'items.*.amount': 'text', 'total_quantity': 'text',
            'total_amount': 'text', 'signed_by': 'text', 'signer': 'text'},
        'roles': {'shipper': 'shipper', 'consignee': 'consignee'},
        'E1': ['contract_no'],
        'E2': ['contract_no', 'carrier', 'sailing_date', 'terms.payment', 'items.*.model'],
        'R1': [('shipper.address', 'consignee.address')],
        'R2': {'kind': 'heading_swap', 'swap_roles': ['shipper', 'consignee']},
    },
    'guarantee_agreement': {
        'fields': {
            'creditor': 'text', 'branch': 'text', 'debtor.name': 'text', 'debtor.biz_no': 'identifier',
            'debtor.ceo': 'text', 'debtor.address': 'text', 'guarantor.name': 'text', 'guarantor.rrn': 'identifier',
            'guarantor.address': 'text', 'guarantor.phone': 'identifier', 'guarantor.relation': 'text',
            'secured_debt': 'text', 'max_amount_korean': 'text', 'max_amount': 'text', 'period': 'text',
            'handwritten.method': 'text', 'handwritten.name': 'text', 'handwritten.max_amount': 'text',
            'handwritten.confirm': 'text', 'contract_date': 'text', 'signature': 'text'},
        'roles': {'debtor': 'debtor', 'guarantor': 'guarantor', 'handwritten.name': 'guarantor',
                  'signature': 'guarantor'},
        'E1': ['guarantor.phone'],
        'E2': ['guarantor.phone', 'guarantor.relation', 'debtor.biz_no', 'period', 'handwritten.confirm',
               'secured_debt'],
        'R1': [('debtor.address', 'guarantor.address')],
        'R2': {'kind': 'heading_swap', 'swap_roles': ['debtor', 'guarantor']},
    },
}

# 판독(맹검) 슬롯: 서식마다 8 판독. C0r 는 C0 와 같은 이미지를 다른 판독자가 다시 읽는다(재판독 신뢰도).
READ_SLOTS = ['S', 'C0', 'C0r', 'I1', 'E1', 'E2', 'R1', 'R2']
# 라벨 변형(L)은 이미지를 바꾸지 않으므로 C0/C0r 판독을 재사용한다.
LABEL_VARIANTS = {'L1': 1, 'L2': 'third'}   # 손상 필드 수: 1개, 범위 필드의 1/3(반올림)

TASK_SCOPE = ('학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목 정보 등 '
              '문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.')


def role_of(form, key):
    """키의 역할(role_of 대상). 가장 긴 접두어 우선."""
    roles = FORMS[form]['roles']
    best = None
    for p, r in roles.items():
        if key == p or key.startswith(p + '.'):
            if best is None or len(p) > len(best[0]):
                best = (p, r)
    return best[1] if best else None
