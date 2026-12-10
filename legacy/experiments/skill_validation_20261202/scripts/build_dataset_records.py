"""datasets/validation_20261202 의 sources.csv, samples.csv, checksums.sha256 을 만든다. 기존 datasets/catalog.py(100개 샘플 집계)는 건드리지 않는다."""
import csv, json, os, hashlib, glob
from PIL import Image
D = 'datasets/validation_20261202'; E = 'experiments/skill_validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); probes = json.load(open(f'{D}/probes.json'))
by = {(v['form'], v['scenario']): k for k, v in key.items()}
names = {}
for form in sorted(os.listdir(f'{D}/sources')):
    lab = json.load(open(f'{D}/sources/{form}/labels.json')); exp = json.load(open(f'{D}/sources/{form}/expected.json'))
    names[form] = lab['doc_name']
rows = []
for form in sorted(names):
    lab = json.load(open(f'{D}/sources/{form}/labels.json')); exp = json.load(open(f'{D}/sources/{form}/expected.json')); im = Image.open(f'{D}/sources/{form}/source.png')
    rows.append({'document_id': form, 'doc_name': names[form], 'group': lab['group'], 'category': lab['category'], 'source_kind': 'synthetic_docgen_render',
                 'docgen_profile_seed': lab['profile_seed'], 'source_png': f'sources/{form}/source.png', 'source_html': f'sources/{form}/source.html',
                 'labels_json': f'sources/{form}/labels.json', 'expected_json': f'sources/{form}/expected.json', 'catalog_json': f'sources/{form}/catalog.json',
                 'image_px': f'{im.width}x{im.height}', 'label_fields': len(lab['fields']), 'expected_facts': len(exp['facts']),
                 'out_of_scope_seal_signature': len(exp['skipped_out_of_scope']), 'kind_fallback_to_text': len(exp['kind_fallback_to_text']), 'blind_id': by[(form, 'SRC')]})
with open(f'{D}/sources.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
GEN = {'F': ('model_generation', 'sonnet(alias)', 'faithful: 가능한 한 똑같이'), 'R': ('model_generation', 'sonnet(alias)', 'redesign: 정보는 같게, 구조·배치는 다르게'),
       'Q': ('model_generation', 'haiku(alias)', 'quick draft: 최소 노력 초안'), }
srows = []
for form in sorted(names):
    for s in ('F', 'R', 'Q', 'P_swap', 'P_drop', 'P_row'):
        h = f'{D}/candidates/{form}/{s}.html'
        if not os.path.exists(h): continue
        if s in GEN: kind, gen, note = GEN[s]
        else: kind, gen, note = 'design_probe', f"hand-edited from {form}/F.html", f"{probes[f'{form}/{s}']['kind']}: 보조 프로브(자연 생성 아님), 영향 필드 {len(probes[f'{form}/{s}']['affected_ids'])}개"
        srows.append({'sample_id': f'validation_20261202/{form}/{s}', 'dataset': 'validation_20261202', 'document_id': form, 'source_kind': 'synthetic_docgen_render',
                      'candidate_kind': kind, 'generator': gen, 'variant': s, 'source_primary_images': f'sources/{form}/source.png', 'source_html': f'sources/{form}/source.html',
                      'generated_html': f'candidates/{form}/{s}.html', 'render_primary_images': f'candidates/{form}/{s}.png', 'blind_id': by[(form, s)],
                      'generator_saw': 'source.png only' if kind == 'model_generation' else 'n/a', 'status': 'complete', 'note': note})
with open(f'{D}/samples.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(srows[0])); w.writeheader(); w.writerows(srows)
with open(f'{D}/checksums.sha256', 'w') as f:
    for p in sorted(glob.glob(f'{D}/**/*', recursive=True)):
        if os.path.isfile(p) and not p.endswith('checksums.sha256'): f.write(f'{hashlib.sha256(open(p, "rb").read()).hexdigest()}  {os.path.relpath(p, D)}\n')
print(len(rows), 'sources;', len(srows), 'samples;', sum(r['candidate_kind'] == 'model_generation' for r in srows), 'natural generations;', sum(r['candidate_kind'] == 'design_probe' for r in srows), 'probes')
