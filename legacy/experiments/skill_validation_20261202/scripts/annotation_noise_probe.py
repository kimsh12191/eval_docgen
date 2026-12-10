"""설계 프로브(보조): F 후보 판독에 대해 라벨의 값 3개를 일부러 틀리게 한 주석을 주고 Training Integrity가 정확히 3건 내려가는지 본다."""
import json, subprocess, sys, os
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'; key = json.load(open(f'{E}/blind_key.json'))
CALC = 'skills/docgen-m1-semantic/scripts/semantic_calculator.py'; res = {}
for b, k in key.items():
    if k['scenario'] != 'F' or k['form'] not in ('pay_stub', 'employment_certificate', 'resident_registration_copy'): continue
    exp = json.load(open(f"{D}/sources/{k['form']}/expected.json"))['facts']
    obs = {f['id']: f for f in json.load(open(f'{E}/reads/m1/{b}_r1.json'))['facts']}
    good = [f for f in exp if f['state'] == 'filled' and obs.get(f['id'], {}).get('value') == f['value']]
    pick = [good[int(len(good) * q)] for q in (0.2, 0.5, 0.8)]; bad = {f['id'] for f in pick}
    ann = {'schema_version': 'docgen-semantic-v1', 'input_id': k['form'], 'document_id': b, 'complete': True, 'page_count': 1,
           'facts': [{'id': f['id'], 'state': f['state'], 'value': (f['value'] + '9') if f['id'] in bad else f['value']} for f in exp]}
    ap = f'{E}/results/m1_annot/{b}_noise_annotation.json'; json.dump(ann, open(ap, 'w'), ensure_ascii=False); op = f'{E}/results/m1_annot/{b}_noise.json'
    subprocess.run([sys.executable, CALC, '--expected', f"{D}/sources/{k['form']}/expected.json", '--observed', f'{E}/reads/m1/{b}_r1.json',
                    '--annotation', ap, '--annotation-mode', 'value', '--output', op], check=True, capture_output=True)
    d = json.load(open(op)); ti = d['training_integrity']; cf = d['content_fidelity']
    res[b] = {'form': k['form'], 'injected_bad_labels': sorted(bad), 'content_fidelity_correct': cf['correct'], 'ti_correct': ti['correct'], 'ti_score': ti['score'],
              'ti_failed': ti.get('failed') and {kk: v for kk, v in ti['failed'].items() if kk in bad}, 'expected_drop': 3, 'observed_drop': cf['correct'] - ti['correct']}
json.dump(res, open(f'{E}/results/annotation_noise_probe.json', 'w'), ensure_ascii=False, indent=1)
for b, v in res.items(): print(v['form'], 'CI correct', v['content_fidelity_correct'], 'TI correct', v['ti_correct'], 'drop', v['observed_drop'], 'TI failed on injected:', v['ti_failed'])
