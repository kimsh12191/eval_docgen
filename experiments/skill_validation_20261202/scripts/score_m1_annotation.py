"""H8: 학습 라벨(값 모드) 유무에 따른 M1 출력. 라벨 = docgen 생성 입력(진짜 KIE 정답). 렌더가 라벨과 다른 프로브에서 Training Integrity가 내려가는지 본다.
상자(box) 모드는 위치 주석(bbox)과 상자 판독이 필요해 이번 자료에는 없으므로 실행하지 않았다."""
import json, os, subprocess, sys
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'; key = json.load(open(f'{E}/blind_key.json'))
CALC = 'skills/docgen-m1-semantic/scripts/semantic_calculator.py'; os.makedirs(f'{E}/results/m1_annot', exist_ok=True); out = {}
for b, k in key.items():
    if k['scenario'] not in ('F', 'P_swap', 'P_drop', 'P_row', 'R', 'Q') or k['role'] == 'reference': continue
    exp = json.load(open(f"{D}/sources/{k['form']}/expected.json"))['facts']
    ann = {'schema_version': 'docgen-semantic-v1', 'input_id': k['form'], 'document_id': b, 'complete': True, 'page_count': 1,
           'facts': [{'id': f['id'], 'state': f['state'], 'value': f['value']} for f in exp]}
    ap = f'{E}/results/m1_annot/{b}_annotation.json'; json.dump(ann, open(ap, 'w'), ensure_ascii=False)
    op = f'{E}/results/m1_annot/{b}.json'
    r = subprocess.run([sys.executable, CALC, '--expected', f"{D}/sources/{k['form']}/expected.json", '--observed', f'{E}/reads/m1/{b}_r1.json',
                        '--annotation', ap, '--annotation-mode', 'value', '--output', op], capture_output=True, text=True)
    if r.returncode: out[b] = {'form': k['form'], 'scenario': k['scenario'], 'error': (r.stderr.strip().splitlines() or ['?'])[-1][:300]}; continue
    d = json.load(open(op)); ti = d['training_integrity'] or {}; cf = d['content_fidelity']
    out[b] = {'form': k['form'], 'scenario': k['scenario'], 'top_scope': d['score_scope'], 'top_score': d['score'],
              'content_fidelity': cf['score'], 'training_integrity': ti.get('score'), 'ti_status': ti.get('status'), 'ti_correct': ti.get('correct')}
json.dump(out, open(f'{E}/results/m1_annotation_summary.json', 'w'), ensure_ascii=False, indent=1)
for b, v in sorted(out.items(), key=lambda x: (x[1]['form'], x[1]['scenario'])): print(v['form'][:12], v['scenario'], v.get('error') or (v['top_scope'], v['content_fidelity'] and round(v['content_fidelity'], 3), v['training_integrity'] and round(v['training_integrity'], 3), v['ti_status']))
