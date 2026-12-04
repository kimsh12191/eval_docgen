"""원천·후보 HTML 생성 → 결함 주입 → PNG 렌더 → 라벨/변형 기록 → 맹검 ID 부여.
python scripts/build.py   (실험 폴더에서 실행해도, 어디서 실행해도 됨)"""
import copy, hashlib, json, random, re, shutil, sys
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dg
from spec import FORMS, SOURCE_SEED, CANDIDATE_SEED, READ_SLOTS

EXP = dg.EXP
STYLE_I1 = ("<style id='i1'>body,.page,.page *{font-family:'Malgun Gothic','Gulim',sans-serif !important}"
            "th{background:#dde8f6 !important} .fv,.hand,.hand *{color:#1a1a1a !important}</style>")


def soup_of(html):
    return BeautifulSoup(html, 'html.parser')


def strip_corrections(s):
    """정정(취소선 이전 값·정정인)을 지운다: 원천·후보 모두 동일 적용(값 판독 모호성 제거)."""
    for el in s.select('s.corr-old, .corr-seal'):
        el.decompose()


def span(s, key):
    return s.find('span', attrs={'data-field': key})


def spans(s, pattern):
    rx = re.compile('^' + re.escape(pattern).replace(r'\*', r'[^.]+') + '$')
    return [x for x in s.find_all('span', attrs={'data-field': True}) if rx.match(x['data-field'])]


def delete_field(s, form, key):
    """라벨+값을 함께 지운다(빈 슬롯이 남으면 '존재'로 판정되므로 라벨도 제거)."""
    for sp in spans(s, key):
        k = sp['data-field']
        if form == 'commercial_invoice':
            if k == 'contract_no':
                sp.find_parent('div', class_='rm').decompose(); continue
            if k == 'terms.payment':
                b = sp.find_parent('b'); prev = b.previous_sibling
                br = b.find_next_sibling('br')
                if isinstance(prev, NavigableString):
                    prev.replace_with(NavigableString(prev.replace('Terms of payment:', '')))
                if br: br.decompose()
                b.decompose(); continue
            if k.startswith('items.') and k.endswith('.model'):
                small = sp.find_parent('span', class_='small'); br = small.find_previous_sibling('br')
                if br: br.decompose()
                small.decompose(); continue
            td = sp.find_parent('td'); td.clear(); td.append(NavigableString(' ')); continue
        if k == 'period' and form == 'power_of_attorney':
            sp.find_parent('div', class_='mt').decompose(); continue
        if k == 'secured_debt':
            sp.find_parent('div').decompose(); continue
        if k == 'holder_signature':
            sp.find_parent('div', class_='sig').decompose(); continue
        td = sp.find_parent('td')
        th = td.find_previous_sibling(['th', 'td'])
        td.clear()
        if th is not None and th.name == 'th':
            th.clear()
            # 행 전체가 비면 행을 지운다
            tr = td.find_parent('tr')
            if all(not c.get_text(strip=True) for c in tr.find_all(['th', 'td'])):
                tr.decompose()


def swap_values(s, a, b):
    """두 칸의 표시 값을 맞바꾼다(data-field 는 위치에 그대로). 라벨(학습 정답)은 원래 키→값을 유지한다."""
    x, y = span(s, a), span(s, b)
    tx, ty = x.get_text(), y.get_text()
    x.string, y.string = ty, tx


def heading_swap(s, form):
    if form == 'power_of_attorney':
        secs = s.select('div.sec')
        t1 = secs[0]; t3 = [d for d in secs if '위임인' in d.get_text()][0]
        t1.string = t1.get_text().replace('대리인(수임인)', '위임인(본인)')
        for node in list(t3.descendants):
            if isinstance(node, NavigableString) and '위임인' in node:
                node.replace_with(NavigableString(node.replace('위임인(본인)', '대리인(수임인)').replace('위임인 구분', '대리인 구분')))
    elif form == 'commercial_invoice':
        lbs = s.select('span.lb')
        a = [x for x in lbs if 'Shipper' in x.get_text()][0]; b = [x for x in lbs if 'Consignee' in x.get_text()][0]
        ta, tb = a.get_text(), b.get_text()
        a.string = tb.replace('②', '①'); b.string = ta.replace('①', '②')
    elif form == 'guarantee_agreement':
        ths = [t for t in s.select('th[rowspan]') if t.get_text(strip=True) in ('채무자', '보증인')]
        a, b = ths
        ta, tb = a.get_text(), b.get_text()
        a.string, b.string = tb, ta
    else:
        raise ValueError(form)


def layout_change(s, form):
    """불변 조건: 글꼴·색 변경 + 같은 구획 안 칸 순서 교환(의미 불변)."""
    s.head.append(BeautifulSoup(STYLE_I1, 'html.parser'))
    if form == 'commercial_invoice':
        for a, b in (('port_of_loading', 'final_destination'), ('carrier', 'sailing_date')):
            ta, tb = span(s, a).find_parent('td'), span(s, b).find_parent('td')
            ca, cb = list(ta.contents), list(tb.contents)
            ta.clear(); tb.clear()
            for c in cb: ta.append(c)
            for c in ca: tb.append(c)
        return
    swapped = 0
    for tr in s.find_all('tr'):
        cells = [c for c in tr.find_all(['th', 'td'], recursive=False)]
        pairs = [(i, i + 1) for i in range(len(cells) - 1)
                 if cells[i].name == 'th' and cells[i + 1].name == 'td' and cells[i + 1].find('span', attrs={'data-field': True})
                 and not cells[i].has_attr('rowspan') and not cells[i + 1].has_attr('colspan')]
        if len(pairs) == 2:
            (a1, a2), (b1, b2) = pairs
            A = [copy.copy(cells[a1]), copy.copy(cells[a2])]; B = [copy.copy(cells[b1]), copy.copy(cells[b2])]
            cells[a1].replace_with(B[0]); cells[a2].replace_with(B[1])
            cells[b1].replace_with(A[0]); cells[b2].replace_with(A[1])
            swapped += 1
            if swapped == 2:
                break


def label_doc(fields):
    """docgen 생성 라벨(학습 정답) → {key: value}. 값 없는 칸(도장·서명 표시 등)은 제외."""
    out = {}
    for f in fields:
        v = f.get('value')
        if v is None or (isinstance(v, str) and not v.strip()):
            continue
        out[f['key']] = v if isinstance(v, str) else str(v)
    return out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    rng = random.Random(20261203)
    manifest = {'forms': {}, 'renderer': {'scale': 2.0, 'viewport': [1200, 1200], 'env': {'DOCGEN_SPECIAL': 'none', 'DOCGEN_HEAVY': '0'}}}
    with dg.Shooter() as sh:
        for form, cfg in FORMS.items():
            fm = {'variants': {}}
            # 원천
            html, fields = dg.make_html(form, SOURCE_SEED)
            s = soup_of(html); strip_corrections(s)
            d = EXP / 'sources' / form; d.mkdir(parents=True, exist_ok=True)
            (d / 'source.html').write_text(str(s), encoding='utf-8')
            info = sh.shot(str(s), d / 'source.png')
            (d / 'source_label.json').write_text(json.dumps(label_doc(fields), ensure_ascii=False, indent=1), encoding='utf-8')
            fm['source'] = {'html': str((d / 'source.html').relative_to(EXP)), 'images': [str(Path(p).relative_to(EXP)) for p in info['images']],
                            'pages': len(info['images'])}
            # 후보
            base_html, cfields = dg.make_html(form, CANDIDATE_SEED)
            base_label = label_doc(cfields)
            for v in ['C0', 'I1', 'E1', 'E2', 'R1', 'R2']:
                s = soup_of(base_html); strip_corrections(s)
                label = dict(base_label); log = {'variant': v}
                if v == 'I1':
                    layout_change(s, form); log['op'] = 'style+within-block order swap'
                elif v in ('E1', 'E2'):
                    deleted = []
                    for k in cfg[v]:
                        deleted += [x['data-field'] for x in spans(s, k)]
                        delete_field(s, form, k)
                    for k in deleted:
                        label.pop(k, None)
                    log.update(op='delete label+value', deleted=deleted)
                elif v == 'R1':
                    for a, b in cfg['R1']:
                        swap_values(s, a, b)
                    log.update(op='ownership value swap', pairs=cfg['R1'])
                elif v == 'R2':
                    r2 = cfg['R2']
                    if r2['kind'] == 'heading_swap':
                        heading_swap(s, form); log.update(op='role heading swap', roles=r2['swap_roles'])
                    else:
                        for a, b in r2['pairs']:
                            swap_values(s, a, b)
                        log.update(op='ownership value swap x3', pairs=r2['pairs'])
                cd = EXP / 'candidates' / form / v; cd.mkdir(parents=True, exist_ok=True)
                (cd / 'candidate.html').write_text(str(s), encoding='utf-8')
                info = sh.shot(str(s), cd / 'candidate.png')
                (cd / 'label.json').write_text(json.dumps(label, ensure_ascii=False, indent=1), encoding='utf-8')
                # 화면 기준 사실(DOM data-field → 표시 텍스트): Layer A 오라클 입력
                dom = {x['data-field']: ' '.join(x.get_text(' ').split()) for x in s.find_all('span', attrs={'data-field': True})}
                log['dom'] = dom
                (cd / 'perturbation.json').write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
                fm['variants'][v] = {'html': str((cd / 'candidate.html').relative_to(EXP)),
                                     'images': [str(Path(p).relative_to(EXP)) for p in info['images']],
                                     'pages': len(info['images']), 'html_sha256': sha(cd / 'candidate.html')}
                print(form, v, len(info['images']), 'pages')
            manifest['forms'][form] = fm
    # 맹검 ID 와 판독 배정 (라틴 방진: 판독자 j 는 서식 f 의 슬롯 (j+f) mod 8 을 읽는다 → 서식마다 1장씩)
    blind = EXP / 'blind'; shutil.rmtree(blind, ignore_errors=True); blind.mkdir()
    key, jobs = {}, {f'reader{j + 1}': [] for j in range(len(READ_SLOTS))}
    used = set()
    for fi, form in enumerate(FORMS):
        for j in range(len(READ_SLOTS)):
            slot = READ_SLOTS[(j + fi) % len(READ_SLOTS)]
            while True:
                bid = 'D' + ''.join(rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
                if bid not in used: used.add(bid); break
            src = manifest['forms'][form]['source']['images'] if slot == 'S' else \
                manifest['forms'][form]['variants']['C0' if slot == 'C0r' else slot]['images']
            pages = []
            for pi, p in enumerate(src, 1):
                dst = blind / f'{bid}_p{pi}.png'; shutil.copy(EXP / p, dst); pages.append(dst.name)
            key[bid] = {'form': form, 'slot': slot, 'reader': f'reader{j + 1}', 'pages': pages}
            jobs[f'reader{j + 1}'].append({'blind_id': bid, 'pages': pages})
    for r in jobs.values():
        rng.shuffle(r)
    (EXP / 'blind_key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf-8')
    (EXP / 'jobs.json').write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding='utf-8')
    (EXP / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
