import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];OLD=R.parent;TOP=OLD.parent;REPO=OLD.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):p.write_text(s,encoding='utf-8')
def main():
    old=TOP/'REPORT.md';archive=TOP/'REPORT_before_metric_revision.md'
    if old.exists() and not archive.exists():shutil.copy2(old,archive)
    write(old,'''# M2·M3 수정 후 실제 서식 재실험 — 2026-12-04

[최종 HTML 보고서](report.html)를 먼저 보세요. 실제 원본·수정 이미지와 구·신 점수를 함께 보여줍니다.

## 결과 해석

- **M2 계산은 개선됐습니다.** 25조건에서 물리 셀 영향 범위를 맞게 집계했고, 작은 추가 분할이 전역 격자를 세분화해 과하게 감점되던 문제를 줄였습니다. 가로·세로 6쌍 병합은 같은 새 구조 점수입니다.
- **작은 오류의 평균 희석은 남습니다.** 한 쌍 병합 점수가 0.962이므로 0.95 합격선이면 여전히 통과합니다. 병합·분할 사건 수와 영향 비율을 함께 봐야 합니다.
- **M3는 아직 준비가 부족합니다.** 정답 표 영역에서는 기존에 보이지 않던 자리 교환을 검출하지만, 독립 판독 17사례 중 13사례의 전체 점수가 미측정이고 값 변경 불변성도 불안정합니다. 역할 이름과 블록 묶음의 대응 문제를 해결해야 합니다.

| 실제 조작 | 기존 | 수정 | 범위 |
|---|---:|---:|---|
| 건강보험 셀 1개 추가 분할 | 0.830 | 0.963 | 정답 구조; 분할 1곳·원본 1셀 영향 |
| 건강보험 가로/세로 6쌍 병합 | 0.850 / 0.907 | 0.757 / 0.757 | 정답 구조; 두 경우 모두 원본 12셀 영향 |
| 건축물대장 큰 표 교환 | 1.000 | 0.702 | 동일 정답 표 bbox/ID의 계산기 비교 |

M2 Geometry는 구조 변경 셀을 제외한 변 위치 오차로 재정의했습니다. 기존 IoU와 새 점수 크기를 직접 비교해 잡음이 해결됐다고 보지 않습니다. 후보 이미지 판독의 구조 정확도는 그대로 47/50입니다.

## 실행과 근거

- [실험 계획](real_html_v3/metric_revision_v4/PLAN.md)
- [수행 기록 MD](real_html_v3/metric_revision_v4/EXECUTION_LOG.md)
- [실제 서식 전체 17사례](real_html_v3/metric_revision_v4/results/main_cases.json)
- [병합·분할 25조건과 반복 판독](real_html_v3/metric_revision_v4/results/m2_sensitivity.json)
- [계산기·회귀·브라우저 검증](real_html_v3/metric_revision_v4/results/report_verification.json)
- [수정 전 실제 서식 보고서](report_before_metric_revision.html)
- [수정 전 병합·분할 보고서](real_html_v3/m2_sensitivity/report.html)

M2 기존 raw 59개 재사용, M3 새 23문서·31페이지 독립 판독. 한글 저장 오류 3건은 별도 새 문맥에서 재판독했고 최초 raw도 보존했습니다. 새 단위검증 15개+기존 회귀 38개, 총 53개 통과. 수정 동기의 같은 사례로 재평가한 개발 실험이며 held-out 검증이나 운영 합격선이 아닙니다. 기존 엔진과 역사적 score7은 보존했고 새 계산기는 별도 버전입니다.
''')
    for filename,notice in (
      ('README.md','> **최신 결과 — 수정 지표 v2 재실험:** [이미지·점수 HTML 보고서](report.html), [수행 기록](real_html_v3/metric_revision_v4/EXECUTION_LOG.md). M2 계산 개선과 M3 역할 대응의 남은 실패를 구분했습니다. 아래 이전 실험 안내는 이력입니다.\n\n'),
      ('EXECUTION_LOG.md','> **최신 수행 — 수정 지표 v2:** [현재 수행 기록](real_html_v3/metric_revision_v4/EXECUTION_LOG.md), [현재 보고서](report.html). 아래 실험 기록은 보존된 이전 단계입니다.\n\n')):
        p=TOP/filename;s=p.read_text(encoding='utf-8')
        if not s.startswith(notice):write(p,notice+s)
    p=OLD/'EXECUTION_LOG.md';s=p.read_text(encoding='utf-8');note='\n\n## 수정 지표 v2 재실험 (2026-12-04)\n\n사용자 요청으로 M2 물리 셀 비교와 M3 역할 대응 계산기를 추가하고 실제 25조건·17사례를 재평가했다. [새 보고서](metric_revision_v4/report.html), [수행 기록](metric_revision_v4/EXECUTION_LOG.md). M2 계산기 개선과 M3 end-to-end 식별 실패를 구분했다. 기존 단계의 수치는 변경하지 않았다.\n'
    if '## 수정 지표 v2 재실험' not in s:write(p,s+note)
    files=[R/'report.html',R/'PLAN.md',R/'READER.md',R/'EXECUTION_LOG.md',R/'reader_plan.json',R/'calculator_freeze.json',R/'input_freeze.json',R/'new_raw_freeze.json',R/'new_raw_freeze_replacement.json',TOP/'report.html',TOP/'REPORT.md',TOP/'report_before_metric_revision.html']
    files+=sorted((R/'scripts').glob('*.*'))+sorted((R/'results').glob('*.json'))
    files+=[REPO/p for p in ['skills/docgen-m2-local/scripts/m2_physical.py','skills/docgen-m3-global/scripts/m3_identity.py','skills/docgen-m2-local/references/physical_v2.md','skills/docgen-m3-global/references/identity_v2.md','skills/docgen-m2-local/SKILL.md','skills/docgen-m3-global/SKILL.md','skills/docgen-eval/SKILL.md','docs/metrics.md','tests/unit/test_structure_v2.py','history/2026-12-04-m2-m3-revision.md','history/HANDOFF.md']]
    manifest={'date_local':'2026-12-04','scope':'Versioned M2/M3 revision; 25 merge/split conditions and 17 actual-form cases; raw freezes transitively retain original inputs',
      'files':[{'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in files if p.is_file()]}
    write(R/'final_artifact_hashes.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    index=TOP/'final_artifact_hashes.json';previous=TOP/'final_artifact_hashes_before_metric_revision.json'
    if index.exists() and not previous.exists():shutil.copy2(index,previous)
    write(index,json.dumps({'current_report':'report.html','sha256':sha(TOP/'report.html'),
      'current_artifacts':'real_html_v3/metric_revision_v4/final_artifact_hashes.json',
      'previous_report':'report_before_metric_revision.html','previous_artifact_index':'final_artifact_hashes_before_metric_revision.json'},ensure_ascii=False,indent=2)+'\n')
    print('Latest report, Markdown, preserved history and artifact hashes finalized.')
if __name__=='__main__':main()
