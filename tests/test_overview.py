import json,unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
from astra_eval.core.scoring import metric, part, event
from report.dashboard import rebuild,save
from report.overview import truth_data,cell

class Overview(unittest.TestCase):
    def test_full_view_and_link(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            root=out/'m1'
            (root/'문서').mkdir(parents=True)
            f=out/'a b.png'
            Image.new('RGB',(100,200),'white').save(f)
            save(out/'combined.json',dict(metrics=['m1'],truth=None))
            row=dict(pair_id='문서',src=[str(f)],gen=[str(f)])
            (root/'inputs.jsonl').write_text(json.dumps(row),encoding='utf8')
            ref=dict(page=1,id='id',box=[10,30,90,160])
            e=event('field absent',ref,None,key='</script>테스트')
            m=metric(part([e],[],1),part([],[],0))
            save(root/'문서/m1.json',dict(m,usage={}))
            rebuild(out,['m1'],False)
            text=(out/'combined.html').read_text(encoding='utf8')
            row=json.loads(text.split('id="data">')[1].split('</script>')[0])['cases'][0]
            self.assertEqual(row['src'],['a%20b.png'])
            self.assertEqual(row['m']['m2']['status'],'not_run')
            m=row['m']['m1']
            self.assertEqual(m['status'],'fail')
            self.assertEqual(m['units'][0]['src'],[[1,100,150,900,800]])
            self.assertEqual(m['units'][0]['parts']['A']['state'],'src_only')
            self.assertEqual(m['parts'][1]['key'],'B_schema')
            self.assertIn('m1/report.html#',m['link'])
            self.assertIn('unitsOf(',text)
            details=(root/'report.html').read_text(encoding='utf8')
            self.assertIn("class='card' id='문서'",details)
            self.assertIn('data-k>종합',details)
            self.assertIn('페이지 요약',details)
            self.assertIn('Astra 상세 근거',details)
            self.assertIn('&lt;/script&gt;',details)

    def test_legacy_expectations_and_unobserved(self):
        m=metric(part([],[],1),part([],[],0))
        cells={k:cell(k,m,{},'doc') for k in ('m1','m2','m3')}
        truth=truth_data(dict(expected=['keep','down','down','check','keep','down','keep']),cells)
        self.assertEqual([c['verdict'] for c in truth['checks']],
                         ['hit','no_result','info','no_result','missed','no_result'])
        self.assertEqual(cells['m1']['status'],'review')


class ReasonNameTests(unittest.TestCase):
    def test_every_reason_in_the_code_has_a_korean_name(self):
        import glob, re
        from report.overview import REASONS
        found = set()
        for f in glob.glob('astra_eval/**/*.py', recursive=True):
            text = open(f, encoding='utf8').read()
            found |= set(re.findall(r"event\(\s*'([^']+)'", text)) | set(re.findall(r"reason='([^']+)'", text))
        self.assertEqual(sorted(found - set(REASONS)), [])
