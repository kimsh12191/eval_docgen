"""Operation-first report of actual edited forms. No artificial/resize cases."""
import json,shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

GROUPS=[
 ('values','값만 변경','표의 선과 셀 구조는 그대로 두고 실제 기재값만 바꿈','M2 유지 · M3 유지'),
 ('merge_columns','가로로 붙은 셀 병합','실제 표의 인접 셀을 합치고 내부 세로 경계를 없앰','M2 하락 · 표 외곽이 같으면 M3 유지'),
 ('merge_rows','세로로 붙은 셀 병합','실제 표의 위아래 셀을 합치고 내부 가로 경계를 없앰','M2 하락 · 표 외곽이 같으면 M3 유지'),
 ('delete_rows','행 삭제','실제 표에서 행 하나를 없앰','M2 하락 · 외곽 유지 시 M3 유지, 외곽 축소 시 배치 변화도 포함'),
 ('delete_columns','열 삭제','실제 표에서 열 하나를 없앰','M2 하락 · 외곽 유지 시 M3 유지, 외곽 축소 시 배치 변화도 포함'),
 ('move_table','표만 다른 곳으로 이동','페이지 전체를 움직이지 않고 실제 표의 선·문구·값을 함께 옮김','M2 유지 · 문서에서 표의 자리가 달라진 만큼 M3 반응'),
 ('swap_tables','표·구획의 순서 교환','실제 표나 제목을 포함한 구획 전체의 읽기 순서를 바꿈','M2 유지 · 눈에 보이는 문서 구성 변화를 M3가 반영하는지 확인'),
 ('swap_body_contents','본문 블록 내용 교환','같은 크기의 두 본문 영역에서 기존 내용만 서로 교환','M2 유지 · 타입과 점유 영역이 같으면 M3 유지'),
]
TITLES={'health_insurance_qualification':'건강보험 자격득실확인서','family_relation_certificate':'가족관계증명서',
 'corporate_registry':'법인 등기사항증명서','building_register':'집합건축물대장',
 'hana_official_001':'하나은행 상속예금 명의변경 의뢰서','hana_official_058':'하나은행 융자상담·차입신청서'}
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    summary=load(ROOT/'results/independent_summary.json')
    review=load(ROOT/'case_review.json')
    selection=load(ROOT/'reader_jobs/selection.json')
    if (ROOT/'reader_jobs/major_addition.json').exists():
        selection['documents']+=load(ROOT/'reader_jobs/major_addition.json')['documents']
    docs={(d['metric'],d['blind_id']):d for d in selection['documents']}
    if (ROOT/'reader_jobs/crop_replacements.json').exists():
        for d in load(ROOT/'reader_jobs/crop_replacements.json')['replacements']:docs['m2',d['blind_id']]=d
    groups=[]
    for key,title,change,expect in GROUPS:
        cases=[]
        for row in summary['rows']:
            if row['group']!=key:continue
            r=review[row['id']]
            def paths(xs):return [p.replace('\\','/') for p in xs]
            source=paths(row['reference_images']);candidate=paths(row['candidate_images'])
            crops_source=paths(docs['m2',row['m2_reference']]['images'])
            crops_candidate=paths(docs['m2',row['m2_candidate']]['images'])
            local=key in ('values','merge_columns','merge_rows','delete_rows','delete_columns')
            body_source=[];body_candidate=[]
            if key=='swap_body_contents' and row['track']=='native':
                evidence=load(ROOT/row['operation_record']['oracle'])
                chosen=set(row['operation_record']['blocks'])
                bs=[x['bbox'] for x in evidence['before']['blocks'] if x['id'] in chosen]
                box=[int(min(b['x'] for b in bs))-4,int(min(b['y'] for b in bs))-4,
                     int(max(b['x']+b['width'] for b in bs))+5,int(max(b['y']+b['height'] for b in bs))+5]
                dest=ROOT/'preview/body_crops';dest.mkdir(parents=True,exist_ok=True)
                for label,path in [('source',source[0]),('candidate',candidate[0])]:
                    target=dest/(row['id']+'_'+label+'.png')
                    with Image.open(ROOT/path) as im:im.crop(box).save(target)
                    if label=='source':body_source=[str(target.relative_to(ROOT))]
                    else:body_candidate=[str(target.relative_to(ROOT))]
            page_scores=[p.get('score') for p in row.get('M3_global',{}).get('pages',[])]
            cases.append({'id':row['id'],'title':TITLES[row['form']],**r,
              'topology':row.get('topology'),'geometry':row.get('geometry'),'global':row.get('global_score'),
              'm2_status':row.get('m2_status'),'m3_status':row.get('m3_status'),
              'oracle':row.get('oracle_target'),'page_scores':page_scores,
              'source':source,'candidate':candidate,'crop_source':crops_source,'crop_candidate':crops_candidate,
              'body_source':body_source,'body_candidate':body_candidate,
              'default_crop':local,'source_html':row['reference_html'].replace('\\','/'),
              'candidate_html':row['candidate_html'].replace('\\','/'),
              'record':f'results/independent/{row["id"]}.json'})
        groups.append({'key':key,'title':title,'change':change,'expect':expect,'cases':cases})
    data={'groups':groups,'cases':summary['cases'],'reads':summary['raw_reads'],
          'forms':len({r['form'] for r in summary['rows']})}
    extra=ROOT/'m2_sensitivity/results/summary.json'
    if extra.exists():
        sensitivity=load(extra)
        data['sensitivity']={'url':'m2_sensitivity/report.html','variants':sensitivity['variants'],
          'reads':sensitivity['raw_reads'],
          'geometry_overlap':sum(r['assays']['geometry']['separated_conservatively'] is False for r in sensitivity['rows'])}
    template=Path(__file__).with_name('report_template.html').read_text(encoding='utf-8')
    html=template.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
    (ROOT/'report.html').write_text(html.replace('__PREFIX__',''),encoding='utf-8')
    # Keep previous report as an honest history, replace the user's existing entry.
    old=ROOT.parent/'report.html';history=ROOT.parent/'report_previous_artificial.html'
    if old.exists() and not history.exists():shutil.copy2(old,history)
    old.write_text(html.replace('__PREFIX__','real_html_v3/'),encoding='utf-8')
    print('Operation-first report written:',old)


if __name__=='__main__':main()
