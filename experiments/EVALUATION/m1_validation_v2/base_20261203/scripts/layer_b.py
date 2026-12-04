"""층 B: 맹검 판독 + 정렬 에이전트 산출물(contract/observed)에 학습 라벨(annotation)을 붙여 계산기를 돌리고,
사전 등록 판정 기준(탐지/오탐/미결)으로 집계한다."""
import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EXP.parents[3] / 'skills/docgen-m1-semantic/scripts'))
from training_semantic import score_training
from layer_a import corrupt, lkeys, summarize

OUT = Path(os.environ.get('M1_OUT_DIR', EXP / 'results' / 'layer_b'))
ALIGN = Path(os.environ.get('M1_ALIGN_DIR', EXP / 'align'))  # G0 재실행은 다른 정렬 폴더를 지정
OUT.mkdir(parents=True, exist_ok=True)
key = json.loads((EXP / 'blind_key.json').read_text(encoding='utf-8'))


def rx(p):
    return re.compile('^' + re.escape(p).replace(r'\*', r'[^.]+') + '$')


def in_scope(contract, k):
    return any(rx(f['id']).match(k) for f in contract['fields'])


def ann(contract, label, doc_id):
    return {'schema_version': 'docgen-semantic-v1', 'input_id': contract['input_id'], 'document_id': doc_id,
            'complete': True, 'facts': [{'id': k, 'state': 'filled', 'value': v} for k, v in label.items() if in_scope(contract, k)]}


def injected(form, slot):
    if slot in ('C0', 'C0r', 'I1', 'S'):
        return []
    p = json.loads((EXP / f'candidates/{form}/{slot}/perturbation.json').read_text(encoding='utf-8'))
    if 'deleted' in p:
        return p['deleted']
    if 'pairs' in p:
        return [x for pr in p['pairs'] for x in pr]
    if 'roles' in p:
        return [k for k in p['dom'] if k.split('.')[0] in p['roles']]
    return []


def verdict(slot, s):
    if s['consistency'] == 'pass':
        return 'pass'
    if s['consistency'] == 'fail':
        return 'fail'
    return 'null'


def main():
    rows = []
    for bid, info in sorted(key.items(), key=lambda x: (x[1]['form'], x[1]['slot'])):
        form, slot = info['form'], info['slot']
        if slot == 'S':
            continue
        W = ALIGN / form
        C = json.loads((W / 'contract.json').read_text(encoding='utf-8'))
        obs_p = W / f'observed_{bid}.json'
        if not obs_p.exists():
            rows.append({'form': form, 'slot': slot, 'blind_id': bid, 'error': 'observed missing'}); continue
        O = json.loads(obs_p.read_text(encoding='utf-8'))
        vdir = 'C0' if slot == 'C0r' else slot
        label = json.loads((EXP / f'candidates/{form}/{vdir}/label.json').read_text(encoding='utf-8'))
        conds = [(slot, label, [])]
        if slot in ('C0', 'C0r'):
            scoped = [k for k in label if in_scope(C, k)]
            for lv, k in (('L1', 1), ('L2', round(len(scoped) / 3))):
                bad = lkeys(scoped, k); lab = dict(label)
                for b in bad:
                    lab[b] = corrupt(lab[b])
                conds.append((lv + ('' if slot == 'C0' else 'r'), lab, bad))
        for cond, lab, bad in conds:
            A = ann(C, lab, bid)
            try:
                r = score_training(C, O, A)
            except Exception as e:
                rows.append({'form': form, 'slot': cond, 'blind_id': bid, 'error': repr(e)}); continue
            (OUT / f'{form}_{cond}_{bid}_m1.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
            s = summarize(r)
            inj = injected(form, slot) if not bad else bad
            flagged = set(s['missing']) | {f for f, _ in s['relation_failed']} | set(s['label_failed']) | \
                set(r['semantic_elements'].get('unknown', [])) | {d['field_id'] for d in r['semantic_relations'].get('unknown', [])} | \
                set(r['image_label_agreement'].get('unknown', []))
            rows.append({'form': form, 'slot': cond, 'blind_id': bid, 'reader': info['reader'], 'summary': s,
                         'elements_unknown': sorted(r['semantic_elements'].get('unknown', [])),
                         'relation_unknown': len(r['semantic_relations'].get('unknown', [])),
                         'label_unknown': len(r['image_label_agreement'].get('unknown', [])),
                         'label_facts_in_scope': len(A['facts']), 'observed_complete': O['complete'],
                         'relations_complete': O.get('relations_complete'),
                         'injected': inj, 'injected_flagged': sorted(set(inj) & flagged),
                         'verdict': verdict(cond, s)})
    (OUT / 'summary.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in rows:
        if 'error' in r:
            print(r['form'][:20], r['slot'], 'ERROR', r['error']); continue
        s = r['summary']
        print(f"{r['form'][:20]:20} {r['slot']:4} {r['verdict']:5} el={s['elements']:7} rel={s['relations']:7} f1={s['f1']} "
              f"status={s['status']} inj={len(r['injected'])} flagged={len(r['injected_flagged'])} miss={len(s['missing'])} labfail={len(s['label_failed'])}")


if __name__ == '__main__':
    main()
