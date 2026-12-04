"""선정 후보 서식을 seed 0 으로 렌더해 모양을 확인한다(설계용, 판독에 쓰지 않음)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dg
FORMS = sys.argv[1].split(',')
out = dg.EXP / 'preview'
with dg.Shooter() as sh:
    for f in FORMS:
        html, fields = dg.make_html(f, 0)
        (out / f'{f}.html').write_text(html, encoding='utf-8')
        info = sh.shot(html, out / f'{f}.png')
        print(f, len(info['images']), 'pages', len(fields), 'keyed fields', flush=True)
