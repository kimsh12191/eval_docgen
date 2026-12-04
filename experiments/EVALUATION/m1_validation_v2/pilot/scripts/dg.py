"""docgen 래퍼: 서식을 HTML 로 만들고(render), HTML 을 PNG 로 찍는다(ImageRenderer).
평가기는 HTML 을 실행하지 않는다. 이 스크립트는 '생성기' 역할이다."""
import os, sys, json
from pathlib import Path
EXP = Path(__file__).resolve().parents[1]
REPO = EXP.parents[3]
DG = REPO / 'document_gen'
sys.path.insert(0, str(DG))
os.chdir(DG)
os.environ.setdefault('DOCGEN_SPECIAL', 'none'); os.environ.setdefault('DOCGEN_HEAVY', '0')
os.environ.setdefault('CHROMIUM_PATH', str(Path.home() / 'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'))
from docgen.registry import load_all
from docgen.entities import make_profile
from docgen.render import render


def make_html(doc_id, seed):
    spec = load_all()[doc_id]
    html, fields, data = render(spec, make_profile(seed), seed)
    return html, [f for f in fields if 'key' in f]


class Shooter:
    def __enter__(self):
        from docgen.image import ImageRenderer
        self.r = ImageRenderer(scale=2.0).__enter__()
        return self

    def shot(self, html, png):
        png = Path(png); png.parent.mkdir(parents=True, exist_ok=True)
        info = self.r.render(html, png)
        return info

    def __exit__(self, *a):
        self.r.__exit__(*a)
