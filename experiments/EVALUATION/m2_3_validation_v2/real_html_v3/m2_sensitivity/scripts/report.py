"""Readable severity-vs-noise report from actual repeated-read results."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    s=load(ROOT/'results/summary.json');groups={}
    for r in s['rows']:groups.setdefault((r['operation'],r['document']),[]).append(r)
    forms={'health_insurance_qualification':'건강보험 자격득실확인서 · 이력 표',
      'building_register':'집합건축물대장 · 공용부분 표','collateral_agreement':'근저당권설정계약서 · 부동산 표시 표'}
    operations={'merge_horizontal':'가로 인접 셀 병합','merge_vertical':'세로 인접 셀 병합',
      'split_original':'기존 병합 셀을 풀어 분할','split_further_horizontal':'기존 셀을 더 잘게 분할'}
    sections=[]
    for op in operations:
        for (operation,form),rows in groups.items():
            if operation!=op:continue
            rows.sort(key=lambda x:x['severity_k']);entry={'id':op+'_'+form,'operation':operations[op],'form':forms[form],
                'baseline':rows[0]['source_table_png'],'source_shape':rows[0]['source_grid_shape'],
                'baseline_noise':next(x for x in s['baseline_noise'] if x['document']==form),'levels':[]}
            for r in rows:
                entry['levels'].append({'id':r['id'],'k':r['severity_k'],'image':r['candidate_table_png'],
                    'html':r['candidate_html'],'shape':r['candidate_grid_shape'],
                    'cells':[r['source_physical_cell_count'],r['candidate_physical_cell_count']],
                    'footprint':r['changed_slot_fraction'],'oracle':r['oracle'],'assays':r['assays'],
                    'repeat':r['candidate_repeat']})
            sections.append(entry)
    rates={m:{'clear':sum(r['assays'][m]['separated_conservatively'] is True for r in s['rows']),
              'overlap':sum(r['assays'][m]['separated_conservatively'] is False for r in s['rows']),
              'unknown':sum(r['assays'][m]['separated_conservatively'] is None for r in s['rows'])} for m in ('topology','geometry')}
    data={'sections':sections,'noise':s['baseline_noise'],'rates':rates,'variants':s['variants'],'reads':s['raw_reads'],
          'conclusion':load(ROOT/'results/conclusion.json') if (ROOT/'results/conclusion.json').exists() else {}}
    template=Path(__file__).with_name('report_template.html').read_text(encoding='utf-8')
    (ROOT/'report.html').write_text(template.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    print('Sensitivity report written',len(sections),'series')
if __name__=='__main__':main()
