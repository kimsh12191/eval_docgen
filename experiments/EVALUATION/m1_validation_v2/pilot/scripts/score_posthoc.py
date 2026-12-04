"""사후(post-hoc) 민감도: 값 비교에서 공백만 무시하면 판정이 어떻게 바뀌는가.
사전 등록 채점(score.py)은 바꾸지 않는다. 결과는 results_posthoc/ 에 쓴다.
- text: 모든 공백 제거 후 비교 ('soonjun606 @ gmail.com' == 'soonjun606@gmail.com')
- date: 모든 공백 제거 후 날짜 해석 ('20 25 년 05 월 19 일' == '2025년 5월 19일')
"""
import sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[4] / 'skills/docgen-m1-semantic/scripts'))
import semantic_calculator as sc

_orig = sc.canonical


def relaxed(value, kind):
    if kind in ('text', 'date'):
        value = ''.join(unicodedata.normalize('NFC', value).split())
    return _orig(value, kind)


sc.canonical = relaxed
import score
score.OUT = HERE.parent / 'results_posthoc'
score.OUT.mkdir(exist_ok=True)
score.main()
