"""Update current report entry points, preserving superseded experiment history."""
import json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT.parent
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    summary=load(ROOT/'results/independent_summary.json');review=load(ROOT/'case_review.json')
    report=PARENT/'REPORT.md';archive=PARENT/'REPORT_previous_artificial.md'
    if report.exists() and not archive.exists():shutil.copy2(report,archive)
    lines=['# M2·M3 — 실제 서식 HTML 수정 검증', '',
      '2026-12-04 재실행. [사례별 HTML 보고서](report.html)를 먼저 보세요.', '',
      '이전 인공 격자·문서 전체 PNG 이동/축소 실험을 대체한다. 선정한 실제 서식 HTML의 표·문구·기재값을 수정하고 다시 렌더했다.', '',
      '## 이번에 읽은 결과', '',
      '- 실제 서식 6종, 수정 전후 17쌍. 값 변경, 가로·세로 셀 병합, 행·열 삭제, 표 이동, 표/구획 순서 교환, 본문 교환.',
      '- M2는 해당 실제 표의 확대 이미지, M3는 문서의 전체 페이지를 독립 판독했다.',
      '- raw 판독 52개를 보존했다. 입력 crop 교정 2개와 큰 표 교환 추가 판독 3개가 포함된다.',
      '- 사례는 기대 반응과 눈에 보이는 차이를 비교해 설명했다. 자동 합격 임계값이나 성공률로 해석하지 않는다.', '',
      '## 핵심 사례', '',
      '| 조작 | 표 격자 | 셀 비율 | 문서 배치 | 읽는 법 |', '|---|---:|---:|---:|---|']
    pick=[('family_relation_certificate__merge_rows','가족관계증명서 셀 병합'),
      ('family_relation_certificate__reorder_table_sections','본인·가족사항 구획 교환'),
      ('building_register__swap_major_tables','전유부분·공용부분 큰 표 교환'),
      ('hana_official_058__swap','하나은행 신청인·여신 구획 교환'),
      ('health_insurance_qualification__move_table','건강보험 이력 표 크게 이동')]
    rows={r['id']:r for r in summary['rows']}
    for key,name in pick:
        r=rows[key];fmt=lambda x:'미측정' if x is None else f'{x:.4f}'
        lines.append(f'| {name} | {fmt(r["topology"])} | {fmt(r["geometry"])} | {fmt(r["global_score"])} | {review[key]["judgment"]} |')
    lines+=['', 'M3는 같은 타입 영역의 점유 면적을 비교하므로, 구획의 정체성이나 읽기 순서가 바뀌어도 점유 면적이 유지되면 높은 점수가 남을 수 있다. 이를 구성 변경 탐지의 성공으로 포장하지 않았다.', '',
      '## 근거와 이력', '',
      '- [실제 재실행 수행 기록](real_html_v3/EXECUTION_LOG.md)',
      '- [독립 판독 수치](real_html_v3/results/independent_summary.json)',
      '- [검증 계획](real_html_v3/PREREGISTRATION.md)',
      '- [브라우저·파일 검증](real_html_v3/results/report_verification.json)',
      '- [이전 접근 정정 기록](CORRECTION_20261204.md)',
      '- 이전 인공 사례 보고서는 `report_previous_artificial.html`, `REPORT_previous_artificial.md`에 이력으로만 보존한다.']
    extra=ROOT/'m2_sensitivity/results/summary.json'
    if extra.exists():
        sensitivity=load(extra)
        lines+=['','## 병합·분할 민감도와 잡음 추가 검증','',
          f'실제 표 3종에서 {sensitivity["variants"]}개 병합·분할 후보를 만들고 원본 3회·후보 2회, raw {sensitivity["raw_reads"]}개를 비교했다.',
          '- 건강보험 한 쌍 병합의 Geometry 신호 0.025는 반복 잡음과 겹쳤다. 원본 최대 반복 손실 0.0267, 동일 가로 병합 후보 반복 손실 0.0456.',
          '- Topology는 이번 25조건에서 관측 잡음과 구분됐지만, 원시 후보 판독 50개 중 3개는 정답 격자와 달랐다.',
          '- 추가분할은 전체 atomic grid를 세분화해 작은 편집에도 큰 하락을 만들었다. 병합/분할 점수를 동일 편집량 척도로 읽으면 안 된다.',
          '- [강도별 이미지·점수·반복 잡음 보고서](real_html_v3/m2_sensitivity/report.html)',
          '- [추가 실험 수행 기록](real_html_v3/m2_sensitivity/EXECUTION_LOG.md)']
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    log=PARENT/'EXECUTION_LOG.md';text=log.read_text(encoding='utf-8')
    notice='> **현재 결과는 실제 HTML 수정 재실행입니다.** 아래는 이전 접근의 이력입니다. [현재 수행 기록](real_html_v3/EXECUTION_LOG.md)과 [현재 보고서](report.html)를 먼저 보세요.\n\n'
    if not text.startswith('> **현재 결과'):log.write_text(notice+text,encoding='utf-8')
    readme=PARENT/'README.md';text=readme.read_text(encoding='utf-8')
    notice2='> **현재 검증:** 실제 서식 HTML을 수정한 [사례별 보고서](report.html), [수행 기록](real_html_v3/EXECUTION_LOG.md). 아래의 270 인공 사례·80 PNG 변환 자료는 이전 실험 이력이며 현재 결론의 근거로 사용하지 않습니다.\n\n'
    if not text.startswith('> **현재 검증'):readme.write_text(notice2+text,encoding='utf-8')
    files=[ROOT/'report.html',PARENT/'report.html',PARENT/'REPORT.md',ROOT/'EXECUTION_LOG.md',ROOT/'PREREGISTRATION.md',ROOT/'case_review.json']
    files+=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'scripts').glob('*.html'))+sorted((ROOT/'results').glob('*.json'))
    manifest={'date_local':'2026-12-04','scope':'corrected actual HTML edits only','files':[
      {'path':str(p.relative_to(PARENT)),'sha256':sha(p)} for p in files]}
    (ROOT/'final_artifact_hashes.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    old=PARENT/'final_artifact_hashes.json';oldarchive=PARENT/'final_artifact_hashes_previous_artificial.json'
    if old.exists() and not oldarchive.exists():shutil.copy2(old,oldarchive)
    old.write_text(json.dumps({'current_report':'report.html','sha256':sha(PARENT/'report.html'),
        'current_artifacts':'real_html_v3/final_artifact_hashes.json',
        'previous_snapshot':'final_artifact_hashes_previous_artificial.json'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Current report, Markdown, logs and hashes updated; old history retained.')
if __name__=='__main__':main()
