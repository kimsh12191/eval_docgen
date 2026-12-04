"""Reader-facing final HTML: expected/actual scores, images, and raw overlays.

Presentation only. Does not alter observations, calculations or preregistration.
Editorial case selection is labelled separately from formal acceptance testing.
"""
import json
from pathlib import Path
from PIL import Image
from common import EXP


def load(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main():
    summary = load(EXP/'results/independent_summary.json')
    selection = load(EXP/'reader_jobs/pilot_selection.json')
    arows = {r['item_id']:r for r in load(EXP/'results/layer_a_rows.json')}
    selected = {r['item_id']:r for r in selection['selected']}
    by_bid = {r['blind_id']:r for r in selection['selected']}
    primary = {}
    repeat = {}
    for job in selection['jobs']:
        for bid in job['blind_ids']:
            target = primary if job['replicate']==1 else repeat
            target[job['metric'],bid] = load(EXP/'reads/independent'/job['job_id']/(bid+'.json'))
    grouped = {}
    for r in summary['rows']: grouped.setdefault(r['item_id'],{})[r['metric']] = r
    noise = {(r['group'],r['metric']):r for r in summary['noise']}
    titles = {'simple':'단순 표', 'merged':'병합 셀이 있는 표', 'mixed':'표·본문 혼합 장면',
              'family_relation_certificate':'가족관계증명서',
              'health_insurance_qualification':'건강보험 자격득실확인서',
              'hf039':'유가증권 수탁약정서', 'hf414':'공공마이데이터 동의서'}
    names = {'L1_merge_1':'셀 한 곳 병합', 'G1_move_15':'표를 오른쪽으로 이동',
             'X1_merge_move':'셀 병합 + 표 이동', 'G_move_3':'페이지 내용을 오른쪽으로 3% 이동',
             'G_scale_90':'페이지 내용을 90%로 축소'}

    def panels(bid, rep=1):
        item = by_bid[bid]
        images = item['images']
        get = repeat if rep==2 else primary
        m3 = get.get(('m3',bid),{}).get('pages',[])
        m2 = get.get(('m2',bid),{}).get('tables',[])
        pages = []
        for n,path in enumerate(images):
            path = path.replace('\\','/')
            with Image.open(EXP/path) as image: w,h = image.size
            regions = m3[n]['regions'] if n<len(m3) else []
            cells = []
            for t in m2:
                if t.get('page',1)!=n+1 or 'x_edges' not in t or 'y_edges' not in t: continue
                bounds = {}
                for r,row in enumerate(t['grid']):
                    for c,v in enumerate(row):
                        if v not in bounds: bounds[v]=[c,r,c+1,r+1]
                        else:
                            b=bounds[v]; b[0]=min(b[0],c);b[1]=min(b[1],r);b[2]=max(b[2],c+1);b[3]=max(b[3],r+1)
                for c,r,C,R in bounds.values():
                    cells.append([t['x_edges'][c]/w*100,t['y_edges'][r]/h*100,t['x_edges'][C]/w*100,t['y_edges'][R]/h*100])
            pages.append({'src':path,'regions':regions,'cells':cells})
        return pages

    specs = [
      {'id':'family_relation_certificate__G_scale_90','bucket':'good','focus':'M3',
       'title':'문서를 줄이자, 페이지 배치 점수가 크게 내려갔습니다',
       'change':'같은 문서 내용을 페이지 중앙에서 90% 크기로 축소했습니다. 표 내부의 행·열은 유지했습니다.',
       'expect':'M2 구조는 유지되고, M3 배치 유사도는 내려가야 합니다.',
       'verdict':'M3의 큰 배치 변화 포착은 기대 방향과 맞습니다.',
       'why':'M3는 0.3564입니다. 같은 이미지를 다시 읽었을 때의 0.9790보다 훨씬 낮아, 이 사례의 변화는 재판독 차이보다 큽니다. M2 Topology는 1.0000을 유지했습니다.',
       'limit':'M2 Geometry는 0.9869로 약간 내려갔습니다. 좌표 판독 오차까지 사라진 것은 아닙니다.'},
      {'id':'simple__G1_move_15','bucket':'good','focus':'M2',
       'title':'표 위치만 옮겨도, M2의 내부 구조 점수는 유지됐습니다',
       'change':'행·열·셀 크기를 그대로 두고 표를 오른쪽으로 이동했습니다.',
       'expect':'페이지 위치를 측정하지 않는 M2 Topology·Geometry는 모두 1이어야 합니다.',
       'verdict':'M2의 위치 이동 불변성을 확인했습니다.',
       'why':'독립 판독으로 얻은 Topology·Geometry가 모두 1.0000입니다. 이 사례에서 M2는 페이지 위치 변화에 반응하지 않았습니다.',
       'limit':'M3도 내려갔지만 영역 분류 오류가 섞여 있습니다. 이 카드는 M2의 성공 사례이며, M3 점수의 정확성까지 확인한 사례는 아닙니다.'},
      {'id':'merged__L1_merge_1','bucket':'good','focus':'M2',
       'title':'표 내부 셀을 병합하자, M2가 구조 변화를 잡았습니다',
       'change':'표 외곽 위치와 크기를 유지한 채 인접한 셀 한 쌍을 병합했습니다.',
       'expect':'M2는 하락하고, 외곽 배치가 같은 M3는 유지돼야 합니다.',
       'verdict':'M2는 정답 구조의 기대 점수와 일치했습니다.',
       'why':'M2 Topology·Geometry가 모두 0.9500으로, 정답 구조를 넣은 계산 결과와 같습니다.',
       'limit':'M3는 0.7792로 내려갔습니다. 같은 사례 안에서도 M2는 기대대로, M3는 기대와 다르게 나왔습니다.'},
      {'id':'hf414__G_scale_90','bucket':'good','focus':'M3',
       'title':'실제 2쪽 동의서의 축소도 M3가 포착했습니다',
       'change':'기존 동의서 2쪽을 각각 90% 크기로 축소했습니다. 정보와 표 구조는 유지했습니다.',
       'expect':'M2 구조는 유지되고, M3 배치 유사도는 내려가야 합니다.',
       'verdict':'M3가 자연 서식의 큰 배치 변화에도 반응했습니다.',
       'why':'M3는 0.5989로 내려갔습니다. 같은 원본을 독립 재판독한 점수는 0.9398이어서, 큰 변화와 재판독 차이를 구분할 수 있었습니다.',
       'limit':'자연 서식 4종의 작은 파일럿 결과입니다. 모든 은행·정부 서식에 대한 보장은 아닙니다.'},
      {'id':'simple__L1_merge_1','bucket':'problem','focus':'M2·M3',
       'title':'작은 셀 병합을 과대평가하고, 배치 변화까지 있다고 읽었습니다',
       'change':'표 위치와 외곽은 그대로이고, 셀 한 쌍만 병합했습니다.',
       'expect':'정답 입력에서는 M2 두 점수 모두 0.9167, M3는 1.0000입니다.',
       'verdict':'변화는 잡았지만, 변화량과 반응하는 지표가 기대와 달랐습니다.',
       'why':'M2 판독자는 실제 4×3 격자에 없는 세로 경계를 추가해 4×4로 읽었습니다. M3 판독자는 제목·부제까지 큰 table 영역으로 묶고 하단 안내·도형을 누락했습니다.',
       'limit':'점수가 낮다고 문서가 그만큼 나빠진 것은 아닙니다. 이 사례는 판독 오류가 점수에 섞인 경우입니다.'},
      {'id':'mixed__C0','repeat':True,'bucket':'problem','focus':'M3',
       'title':'똑같은 이미지인데, M3는 0.6662가 나왔습니다',
       'change':'문서를 바꾸지 않았습니다. 동일한 PNG를 서로 다른 문맥의 판독자가 읽었습니다.',
       'expect':'변경이 없으므로 유사도는 1에 가까워야 합니다.',
       'verdict':'이미지보다 판독 결과가 달라져 점수가 크게 내려갔습니다.',
       'why':'1차 판독은 제목·부제·표를 큰 table로 묶고 하단 영역을 빠뜨렸습니다. 재판독은 heading/text/table/graphic을 따로 잡았습니다. 아래에서 “M3 판독 영역”을 켜면 차이가 보입니다.',
       'limit':'0.6662는 문서가 다르다는 근거가 아닙니다. 영역 인벤토리·타입·경계 판독의 불안정성을 보여줍니다.'},
      {'id':'health_insurance_qualification__G_move_3','bucket':'uncertain','focus':'M3',
       'title':'작은 이동은, 재판독 차이보다 신호가 작았습니다',
       'change':'문서 전체 내용을 오른쪽으로 3% 이동했습니다.',
       'expect':'M2는 유지되고 M3는 내려가되, 하락이 판독 잡음과 구분돼야 합니다.',
       'verdict':'방향은 맞지만, 이 점수만으로 작은 차이를 확실하게 구분하기 어렵습니다.',
       'why':'이동 후보의 M3는 0.9340입니다. 그런데 같은 원본을 재판독한 점수는 더 낮은 0.9046이었습니다. 실제 이동보다 판독 방식 차이가 더 큰 하락을 만들었습니다.',
       'limit':'내려갔다는 사실만으로 성공으로 세면 안 됩니다. 이 사례는 “판단 유보”로 보여줍니다.'},
      {'id':'mixed__G1_move_15','bucket':'uncertain','focus':'M2',
       'title':'표를 이동했을 뿐인데, M2가 경계를 확정하지 못했습니다',
       'change':'표 내부를 유지하고 위치만 옮겼습니다.',
       'expect':'M2 Topology·Geometry는 유지돼야 합니다.',
       'verdict':'점수가 낮은 사례가 아니라, 측정하지 못한 사례입니다.',
       'why':'판독자는 좁고 어긋난 상단 셀 경계를 확정하지 못해 unknown으로 남겼습니다. 따라서 M2 두 점수는 null, 상태는 partial입니다.',
       'limit':'미측정을 0점이나 성공으로 바꾸지 않았습니다. 이 사례에서 불변성을 확인했다고 말할 수 없습니다.'},
      {'id':'hf039__G_move_3','bucket':'uncertain','focus':'M3',
       'title':'점수는 내려갔지만, 이동과 잘림 효과가 섞일 수 있습니다',
       'change':'약정서 내용을 오른쪽으로 3% 이동했습니다.',
       'expect':'순수 이동이라면 M2는 유지되고 M3만 하락해야 합니다.',
       'verdict':'가장자리 잘림 가능성이 있어, 순수 이동의 성공 사례로 단정하지 않았습니다.',
       'why':'원본 내용의 가장자리 좌표를 검사한 결과 이동 후 페이지 바깥으로 나갈 수 있는 부분이 있었습니다. 아래 이미지를 확인할 수 있도록 교락 표시를 유지했습니다.',
       'limit':'M3 0.8721의 하락량 전체를 이동 효과로 해석할 수 없습니다.'},
    ]
    cards = []
    for n,s in enumerate(specs):
        item = selected[s['id']]
        bid = item['blind_id']; group = item.get('profile',item.get('form'))
        baseline = selected[group+'__C0']['blind_id']
        if s.get('repeat'):
            scores = {**{k:v for k,v in noise[group,'m2'].items() if k in ('topology','geometry')},
                      'global':noise[group,'m3']['global']}
            left,right = panels(bid),panels(bid,2)
            labels = ['동일 이미지 · 1차 판독','동일 이미지 · 독립 재판독']
        else:
            g = grouped[s['id']]
            scores = {k:g['m2'].get(k) for k in ('topology','geometry')}
            scores['global'] = g['m3'].get('global')
            left,right = panels(baseline),panels(bid)
            labels = ['원본 · C0','변형 후보']
        cards.append({**s,'number':n+1,'document':titles[group],
                      'source_kind':'통제 장면' if item['tier']=='controlled' else '실제 서식 기반 합성 문서',
                      'scores':scores,'oracle':arows.get(s['id'],{}).get('scores'),
                      'repeat_scores':{k:noise[group,'m2'].get(k) for k in ('topology','geometry')}|{'global':noise[group,'m3'].get('global')},
                      'left':left,'right':right,'panel_labels':labels,
                      'raw_details':'results/independent_summary.json'})
    all_rows = []
    for ident,g in grouped.items():
        item = selected[ident]; group=item.get('profile',item.get('form'))
        all_rows.append({'id':ident,'document':titles[group], 'change':names.get(item['variant'],item['variant']),
                         'scores':{k:g['m2'].get(k) for k in ('topology','geometry')}|{'global':g['m3'].get('global')},
                         'expected':item['expected'],'partial':g['m2']['status']!='compared',
                         'clip':g['m2'].get('clipping_confound',False)})
    data={'cards':cards,'rows':all_rows,'noise':[
       {'document':titles[group],**{k:noise[group,'m2'].get(k) for k in ('topology','geometry')},'global':noise[group,'m3'].get('global')}
       for group in ('simple','merged','mixed','family_relation_certificate','health_insurance_qualification','hf039','hf414')],
       'families':{k: {'n':v['n'],'pass':v['expected_pass']} for k,v in load(EXP/'results/layer_a_summary.json')['families'].items()}}
    template=Path(__file__).with_name('final_report_template.html').read_text(encoding='utf-8')
    output=template.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
    (EXP/'report.html').write_text(output,encoding='utf-8')
    print('report.html: 9 editorial cases, 17 independent comparisons, 7 repeat controls')


if __name__=='__main__':main()
