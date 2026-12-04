"""렌더 HTML 에 결함/변형을 넣는 DOM 조작. 학습 라벨은 build.py 가 따로 관리한다.
두 종류의 서식을 다룬다:
- 트레이스 서식(hana_official_*, gov_*): 캡션 = span.printed(절대 위치), 값 = div.ov > … > [data-field]
- 코드 서식/재배치(V4): 캡션 = th 등 표 칸, 값 = 표 칸 안의 [data-field]
"""
import copy
import re
from bs4 import BeautifulSoup, NavigableString

CAP_TAGS = ['span', 'th', 'td', 'div', 'b', 'h1', 'h2', 'h3', 'h4', 'p', 'li', 'dt', 'caption', 'strong']


def norm(t):
    return re.sub(r'\s+', '', t or '')


def text_of(el):
    return ' '.join(el.get_text(' ').split())


def vel(s, key):
    el = s.find(attrs={'data-field': key})
    if el is None:
        raise KeyError('no data-field ' + key)
    return el


def container(el):
    ov = el.find_parent('div', class_='ov')
    return ov if ov is not None else el


def find_caps(s, text):
    """캡션 텍스트와 (공백 무시) 정확히 같은 가장 안쪽 요소들, 문서 순서. 값 요소는 제외."""
    want = norm(text)
    hits = []
    for el in s.find_all(CAP_TAGS):
        if el.has_attr('data-field') or el.find(attrs={'data-field': True}) is not None:
            continue
        if norm(el.get_text()) == want:
            hits.append(el)
    return leafmost(hits)


def leafmost(hits):
    return [h for h in hits if not any(x is not h and x in h.descendants for x in hits)]


def cap(s, text, nth=0):
    hits = leafmost(find_caps(s, text))
    if not hits:
        raise KeyError('no caption ' + text)
    return hits[nth]


def set_text(el, t):
    el.clear()
    el.append(NavigableString(t))


def resolve(s, t, key):
    return t.replace('@value', text_of(vel(s, key))) if '@value' in t else t


def op_delete(s, key, captions, relayout=False):
    el = vel(s, key)
    tr = el.find_parent('tr')
    if relayout and tr is not None:
        tr.decompose(); return
    c = container(el)
    if c is not el:                      # 트레이스 서식
        c.decompose()
    else:
        td = el.find_parent(['td', 'th'])
        if td is not None and len(td.find_all(attrs={'data-field': True})) == 1:
            td.clear()
        else:
            el.decompose()
    for t in captions:
        try:
            hits = leafmost(find_caps(s, t))
        except KeyError:
            continue
        if not hits:
            continue
        h = hits[0]
        if tr is not None:              # 같은 행의 캡션을 우선
            same = [x for x in hits if x.find_parent('tr') is tr]
            h = same[0] if same else h
        if h.name in ('th', 'td'):
            h.clear()
        else:
            h.decompose()


def op_blank(s, key):
    set_text(vel(s, key), '')


def op_drop_caption(s, text, nth):
    h = cap(s, text, nth)
    if h.name in ('th', 'td'):
        h.clear()
    else:
        h.decompose()


def op_insert_like(s, key, caption, value):
    """key 가 있는 표 행 다음에 '캡션 | 값' 행을 새로 넣는다(데이터 바인딩 없음 = 학습 라벨에 없는 글자)."""
    value = resolve(s, value, key)
    el = vel(s, key)
    tr = el.find_parent('tr')
    if tr is None:
        raise ValueError('insert_like needs a table row: ' + key)
    width = sum(int(c.get('colspan', 1)) for c in tr.find_all(['th', 'td'], recursive=False))
    new = BeautifulSoup(f'<tr><th>{caption}</th><td colspan="{max(1, width - 1)}"><span class="fv">{value}</span></td></tr>',
                        'html.parser').tr
    tr.insert_after(new)


def op_merge(s, a, b):
    ea, eb = vel(s, a), vel(s, b)
    set_text(ea, text_of(ea) + ' ' + text_of(eb))
    set_text(eb, '')


def record_els(s, group, idx):
    pre = f'{group}.{idx}.'
    return [x for x in s.find_all(attrs={'data-field': True}) if x['data-field'].startswith(pre)]


def op_delete_record(s, group, idx):
    els = record_els(s, group, idx)
    if not els:
        raise KeyError(f'no record {group}.{idx}')
    trs = {id(x.find_parent('tr')): x.find_parent('tr') for x in els if x.find_parent('tr') is not None}
    if trs and all(x.find_parent('tr') is not None for x in els):
        for tr in trs.values():
            tr.decompose()
    else:
        for x in els:
            c = container(x)
            if c is x:
                set_text(x, '')
            else:
                c.decompose()


def op_set(s, key, text):
    set_text(vel(s, key), resolve(s, text, key))


def op_swap(s, a, b):
    ea, eb = vel(s, a), vel(s, b)
    ta, tb = text_of(ea), text_of(eb)
    set_text(ea, tb); set_text(eb, ta)


def op_rotate(s, keys):
    els = [vel(s, k) for k in keys]
    vals = [text_of(e) for e in els]
    for i, e in enumerate(els):
        set_text(e, vals[i - 1])


def op_swap_caption(s, t1, n1, t2, n2):
    a, b = cap(s, t1, n1), cap(s, t2, n2)
    ta, tb = a.get_text(), b.get_text()
    set_text(a, tb); set_text(b, ta)


def op_remove_text(s, text):
    n = 0
    for node in list(s.find_all(string=True)):
        if text in node:
            node.replace_with(NavigableString(node.replace(text, '')))
            n += 1
    if not n:
        # 공백이 달라 정확히 안 맞으면 캡션 요소 단위로 지운다
        for h in leafmost(find_caps(s, text)):
            h.decompose(); n += 1
    if not n:
        raise KeyError('text not found: ' + text)


def op_replace_text(s, old, new):
    n = 0
    for node in list(s.find_all(string=True)):
        if old in node:
            node.replace_with(NavigableString(node.replace(old, new))); n += 1
    if not n:
        raise KeyError('text not found: ' + old)


def op_clip(s, key):
    el = vel(s, key)
    c = container(el)
    if c is not el:
        c['style'] = c.get('style', '') + ';width:28px !important;overflow:hidden !important;white-space:nowrap'
    else:
        el['style'] = (el.get('style', '') + ';display:inline-block;max-width:2.2em;overflow:hidden;'
                       'white-space:nowrap;vertical-align:bottom')


def op_hide(s, key):
    el = vel(s, key)
    el['style'] = el.get('style', '') + ';color:#fdfdfc !important'


def op_move_record(s, group, idx, target):
    els = record_els(s, group, idx)
    tr = els[0].find_parent('tr')
    dest = next(x for x in s.find_all(attrs={'data-field': True}) if x['data-field'].startswith(target + '.'))
    dtr = dest.find_parent('tr')
    tr.extract()
    dtr.insert_after(tr)


OPS = {'delete': op_delete, 'blank': op_blank, 'drop_caption': op_drop_caption, 'insert_like': op_insert_like,
       'merge': op_merge, 'delete_record': op_delete_record, 'set': op_set, 'swap': op_swap, 'rotate': op_rotate,
       'swap_caption': op_swap_caption, 'remove_text': op_remove_text, 'replace_text': op_replace_text,
       'clip': op_clip, 'hide': op_hide, 'move_record': op_move_record}


def apply(html, ops, relayout=False):
    s = BeautifulSoup(html, 'html.parser')
    for op in ops:
        name, args = op[0], list(op[1:])
        if name == 'delete':
            OPS[name](s, *args, relayout=relayout)
        else:
            OPS[name](s, *args)
    return str(s)


# ---------------------------------------------------------------------------
# V1: 글꼴·색만 바꾼다(약한 변형). V4: 의미 구조를 완전히 다른 모양으로 다시 그린다(강한 변형).
# ---------------------------------------------------------------------------
STYLE_V1 = ("<style>body,.page,.page *{font-family:'Batang','Gungsuh',serif !important}"
            ".fv,.hand,.hand *{color:#16365c !important} th{background:#f3ead7 !important}</style>")


def v1(html):
    s = BeautifulSoup(html, 'html.parser')
    (s.head or s).append(BeautifulSoup(STYLE_V1, 'html.parser'))
    return str(s)


V4_CSS = """
body{margin:0;background:#fff;font-family:'Malgun Gothic','Segoe UI',sans-serif;color:#222}
.page{width:794px;min-height:1123px;box-sizing:border-box;padding:36px 40px;background:#fbfbf8}
h1{font-size:20px;letter-spacing:1px;border-left:8px solid #7a3e9d;padding:6px 12px;margin:0 0 18px;background:#f1e9f7}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{border:1px solid #c9c9c9;border-radius:10px;padding:10px 12px;background:#fff;break-inside:avoid}
.card.wide{grid-column:1 / span 2}
.card h2{font-size:13px;margin:0 0 8px;color:#7a3e9d;border-bottom:1px dashed #b9a2c9;padding-bottom:4px}
table{border-collapse:collapse;width:100%;font-size:11.5px}
.kv th{width:38%;text-align:left;font-weight:600;color:#555;padding:3px 6px;vertical-align:top}
.kv td{padding:3px 6px;border-bottom:1px dotted #ddd}
.rec th{background:#efe6f5;font-size:11px;padding:4px;border:1px solid #d8cde0}
.rec td{border:1px solid #e2e2e2;padding:4px;text-align:center}
.foot{margin-top:18px;font-size:10px;color:#888;text-align:right}
"""


def v4(html, title, sections):
    """원래 렌더의 data-field 값을 그대로 옮겨 재배치 문서를 만든다(값·키 불변 → 학습 라벨 그대로)."""
    s = BeautifulSoup(html, 'html.parser')
    val = {x['data-field']: text_of(x) for x in s.find_all(attrs={'data-field': True})}
    parts = []
    for heading, body in sections:
        if isinstance(body, tuple) and body[0] == 'table':
            _, group, cols = body
            idx = sorted({int(k.split('.')[1]) for k in val if k.startswith(group + '.') and k.split('.')[1].isdigit()
                          and val[k].strip()})
            rows = ''.join('<tr>' + ''.join(
                f'<td><span class="fv" data-field="{group}.{i}.{c}">{val.get(f"{group}.{i}.{c}", "")}</span></td>'
                for c, _ in cols) + '</tr>' for i in idx)
            head = ''.join(f'<th>{h}</th>' for _, h in cols)
            parts.append(f'<div class="card wide"><h2>{heading}</h2><table class="rec"><tr>{head}</tr>{rows}</table></div>')
        elif isinstance(body, tuple) and body[0] == 'list':
            _, group, capt = body
            idx = sorted({int(k.split('.')[1]) for k in val if k.startswith(group + '.') and val[k].strip()})
            rows = ''.join(f'<tr><th>{capt} {n + 1}</th><td><span class="fv" data-field="{group}.{i}">{val[f"{group}.{i}"]}</span></td></tr>'
                           for n, i in enumerate(idx))
            parts.append(f'<div class="card"><h2>{heading}</h2><table class="kv">{rows}</table></div>')
        else:
            rows = ''.join(f'<tr><th>{capt}</th><td><span class="fv" data-field="{k}">{val.get(k, "")}</span></td></tr>'
                           for k, capt in body if k in val)
            parts.append(f'<div class="card"><h2>{heading}</h2><table class="kv">{rows}</table></div>')
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{V4_CSS}</style></head><body>'
            f'<section class="page a4"><h1>{title}</h1><div class="grid">{"".join(parts)}</div>'
            f'<div class="foot">재배치 사본 · 합성 데이터</div></section></body></html>')
