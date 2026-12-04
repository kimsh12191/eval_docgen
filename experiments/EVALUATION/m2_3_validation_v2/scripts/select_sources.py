"""Inventory requested families; snapshot selected forms; reuse or locally render.

Local generation is explicitly authorized by the user for experiment copies.
The original generator and forms are read-only dependencies. No Studio writes.
"""
import json
import os
from pathlib import Path
import re
import shutil
import sys
from common import EXP, REPO, FORMS, BASE_FORMS, ADDITIONS, dump, sha


def main():
    inventory = []
    for p in sorted(FORMS.iterdir()):
        if not p.is_dir() or not p.name.startswith(('hana', 'gov', 'hf')):
            continue
        card = p / 'FORM.md'
        text = card.read_text(encoding='utf-8') if card.exists() else ''
        template = p / 'look/template.html.j2'
        html = template.read_text(encoding='utf-8') if template.exists() else ''
        m = re.search(r'쪽 수:\*\* (\d+)', text)
        inventory.append({'id': p.name, 'title': text.splitlines()[0] if text else p.name,
                          'card_pages': int(m.group(1)) if m else None,
                          'pdf_background': (p / 'look/original.pdf').exists(),
                          'template_chars': len(html), 'html_table_tags': html.count('<table'),
                          'selected': p.name in BASE_FORMS or p.name in ADDITIONS})
    dump(EXP / 'selection/inventory.json', inventory)
    all_ids = BASE_FORMS + list(ADDITIONS)
    snapshot_manifest = []
    for ident in all_ids:
        src = FORMS / ident
        dst = EXP / 'form_snapshots' / ident
        if not dst.exists():
            shutil.copytree(src, dst)
        for f in sorted(dst.rglob('*')):
            if f.is_file():
                snapshot_manifest.append({'path': str(f.relative_to(EXP)), 'sha256': sha(f),
                                          'source': str(src / f.relative_to(dst))})
    dump(EXP / 'selection/snapshot_manifest.json', snapshot_manifest)

    os.environ.setdefault('DOCGEN_SPECIAL', 'none')
    os.environ.setdefault('DOCGEN_HEAVY', '0')
    os.environ.setdefault('CHROMIUM_PATH', str(Path.home() / 'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    sys.path.insert(0, str(REPO / 'document_gen'))
    from docgen.registry import load_all
    from docgen.entities import make_profile
    from docgen.render import render
    from docgen.image import ImageRenderer
    registry = load_all()
    selected = []
    with ImageRenderer(scale=1.25) as renderer:
        for ident in all_ids:
            dest = EXP / 'sources' / ident
            dest.mkdir(parents=True, exist_ok=True)
            old = REPO / 'experiments/EVALUATION/m1_validation_v2/pilot/sources' / ident / 's0'
            if ident in BASE_FORMS and old.exists():
                for f in old.iterdir():
                    if f.is_file() and f.suffix in ('.html', '.png', '.json'):
                        shutil.copy2(f, dest / f.name)
                provenance = 'reused_m1_seed0'
            else:
                html, fields, data = render(registry[ident], make_profile(0), 0)
                (dest / 'source.html').write_text(html, encoding='utf-8')
                dump(dest / 'label.json', fields)
                info = renderer.render(html, dest / 'source.png')
                dump(dest / 'render_metadata.json', info)
                provenance = 'local_generator_seed0_user_authorized'
            imgs = sorted(dest.glob('source*.png'))
            if not imgs:
                raise RuntimeError(f'No source images: {ident}')
            card = (FORMS / ident / 'FORM.md').read_text(encoding='utf-8')
            selected.append({'id': ident, 'title': card.splitlines()[0].lstrip('# '),
                             'reason': ADDITIONS.get(ident, 'M1 파일럿의 기존 복잡한 표 중심 문서'),
                             'addition': ident in ADDITIONS, 'provenance': provenance,
                             'pages': len(imgs),
                             'images': [str(x.relative_to(EXP)) for x in imgs],
                             'html_sha256': sha(dest / 'source.html')})
            print(ident, len(imgs), provenance, flush=True)
    dump(EXP / 'selection/selected.json', selected)
    md = ['# M2·M3 서식 선정', '', '기존 10종 + 추가 6종. 원본 서식과 생성기 파일은 변경하지 않음.', '',
          '장문·본문 중심·PDF 배경·색상 구획을 보완했다. 그림/차트 중심 문서의 자연 사례는 여전히 부족하다.', '',
          '| ID | 문서 | 쪽 | 선정 이유 |', '|---|---|---:|---|']
    md += [f"| {x['id']} | {x['title']} | {x['pages']} | {x['reason']} |" for x in selected]
    (EXP / 'selection/SELECTION.md').write_text('\n'.join(md) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
