"""Experiment-local utilities. Never writes into document_gen or metric skills."""
from pathlib import Path
import hashlib
import json
import sys

EXP = Path(__file__).resolve().parents[1]
REPO = EXP.parents[2]
FORMS = REPO / 'document_gen/docgen/forms'

BASE_FORMS = [
    'hana_official_001', 'hana_official_058', 'hana_official_049', 'hana_official_199',
    'collateral_agreement', 'building_register', 'corporate_registry',
    'family_relation_certificate', 'gov_building_general', 'health_insurance_qualification',
]
ADDITIONS = {
    'hana_personal_agreement': '본문·약정 조항과 기재 표가 혼합된 장문 다쪽 문서',
    'hana_corporate_agreement': '기업 약정서의 조항·항목·서명 영역 혼합',
    'gov_withholding': '정부 원천징수 서식의 다쪽·고밀도 병합 구조',
    'hf039': 'PDF 배경의 약정 본문·표·서명 혼합',
    'hf409': '국문 설명서 8쪽: 표보다 본문·목록 중심의 Global 사례',
    'hf414': '색상 구획·정보 제공 표·설명 본문이 혼합된 2쪽 PDF',
}

def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def engines():
    sys.path.insert(0, str(REPO / 'skills/docgen-m2-local/scripts'))
    sys.path.insert(0, str(REPO / 'skills/docgen-m3-global/scripts'))
    from m4_geometry import score_bundle
    from m6_layout import compare_documents
    return score_bundle, compare_documents
