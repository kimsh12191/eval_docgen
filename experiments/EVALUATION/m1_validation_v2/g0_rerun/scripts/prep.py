"""G0 재실행 입력 준비: 판독 원본(reads/)은 그대로 재사용한다.
정렬자에게 새로 주는 것: 맹검 이름의 후보 HTML 사본, 라벨 키 목록(값 없음)."""
import json, re, shutil
from pathlib import Path
from bs4 import BeautifulSoup

R = Path(__file__).resolve().parents[1]
EXP = R.parent / 'base_20261203'
key = json.loads((EXP / 'blind_key.json').read_text(encoding='utf-8'))
(R / 'html').mkdir(exist_ok=True)
forms = sorted({v['form'] for v in key.values()})
for bid, v in key.items():
    if v['slot'] == 'S':
        continue
    slot = 'C0' if v['slot'] == 'C0r' else v['slot']
    s = BeautifulSoup((EXP / f"candidates/{v['form']}/{slot}/candidate.html").read_text(encoding='utf-8'), 'html.parser')
    for el in s.select('[id]'):
        if el.name == 'style':
            del el['id']          # I1 스타일 태그 id 가 변형 이름을 드러내지 않게
    (R / 'html' / f'{bid}.html').write_text(str(s), encoding='utf-8')
for f in forms:
    d = R / 'align' / f; d.mkdir(parents=True, exist_ok=True)
    shutil.copy(EXP / 'align' / f / 'generated.html', d / 'generated.html')
    lab = json.loads((EXP / f'sources/{f}/source_label.json').read_text(encoding='utf-8'))
    keys = sorted({re.sub(r'\.\d+(?=\.|$)', '.*', k) for k in lab})
    (d / 'label_keys.json').write_text(json.dumps({'form': f, 'label_keys': keys,
        'note': 'training label key schema only (no values). Numeric record segments generalized to *.'}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f, keys)
