"""Model review of open items, the score range, the relay/cache and the source-form schema."""
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np

from astra_eval import engine, schema
from astra_eval.core import model, questions as qa
from astra_eval.core.config import REVIEW
from astra_eval.core.labels import is_field, is_role, vocabulary
from astra_eval.core.scoring import event, metric, part, settle
from astra_eval.m1.proposals import adjudicate, fixed_bindings
from astra_eval.m1.verification import guard


def page(n=1):
    im = np.full((300, 400), 255, np.uint8)
    im[40:60, 30:120] = 0
    return dict(page=n, shape=[300, 400], _gray=im, words=[dict(text='성명', box=[30, 40, 120, 60])],
                blocks=[dict(box=[20, 30, 380, 120], cells=[], labels=[dict(text='성명', box=[30, 40, 120, 60], cell=0)])],
                error=None)


def ref(box, n=1):
    return dict(page=n, box=box, id=f'{n}.0')


def m2_with_review():
    lost = ref([20, 30, 380, 120])
    ra = [event('region unmatched', dict(lost), None, loss_count=3),
          event('possible new label', dict(lost), dict(ref([30, 40, 120, 60])), key='성명'),
          event('verification budget', dict(lost), dict(lost), remaining=2)]
    rb = [event('region unmatched', dict(lost), None, loss_count=4)]
    return metric(part([], ra, 2), part([], rb, 1))


class ScoreRangeTests(unittest.TestCase):
    def test_open_items_lower_the_worst_case_only(self):
        m = m2_with_review()
        self.assertEqual(m['score'], 1.0)
        self.assertEqual(m['open'], 3 + 1 + 4)            # the budget note is a gap, not a defect
        self.assertEqual(m['score_low'], round(7 / (7 + 3 * 8), 6))

    def test_settle(self):
        m = m2_with_review()
        unmatched = [m['A']['review'][0], m['B']['review'][0]]
        new_label = m['A']['review'][1]
        answers = {id(r): dict(decision='loss', evidence='표가 없다') for r in unmatched}
        answers[id(new_label)] = dict(decision='keep', evidence='같은 라벨이 있다')
        s = settle(m, answers)
        self.assertEqual((s['A']['defects'], s['B']['defects']), (3, 4))
        self.assertEqual(s['A']['cleared'][0]['key'], '성명')
        self.assertEqual([r['reason'] for r in s['A']['review']], ['verification budget'])
        self.assertEqual(s['score'], s['score_low'])


class QuestionTests(unittest.TestCase):
    def test_collect_merges_axes_and_skips_gaps(self):
        m = m2_with_review()
        qs = qa.collect('M2', m)
        self.assertEqual(len(qs), 2)
        self.assertEqual(len(qs[0]['items']), 2)          # the same unmatched region on A and B
        self.assertIn('없나', qs[0]['check'])
        candidate = dict(axis='B', key='주소', other='성명', priority=5, src=ref([30, 40, 120, 60]),
                         gen=ref([30, 40, 120, 60]), reason='test')
        self.assertIs(qa.collect('M1', metric(part([], [], 1), part([], [], 1)), [candidate])[0]['item'], candidate)

    def test_request_images(self):
        qs = qa.collect('M2', m2_with_review())
        for text_only, n in [(True, 0), (False, 1)]:
            prompt, images = qa.request(qs, [page()], [page()], text_only)
            self.assertEqual(len(images), n)
            self.assertIn('"id":2', prompt)
        self.assertEqual(images[0].shape[1], 2 * qa.SIDE + 10)

    def test_answers_are_validated(self):
        qs = [dict(item={})] * 2
        good = dict(items=[dict(id=1, decision='keep', evidence='같다'),
                           dict(id=2, decision='loss', evidence='바뀜', relation='owner', before='신청인', after='대리인')])
        self.assertEqual(qa.answers(good, qs)[1]['relation'], 'owner')
        for bad in [dict(items=good['items'][:1]), dict(items=[good['items'][0]] * 2),
                    dict(items=[dict(id=1, decision='maybe', evidence='?'), good['items'][1]])]:
            with self.assertRaises(ValueError):
                qa.answers(bad, qs)
        self.assertEqual(model.answer_json('<think>{"x":0}</think>```json\n{"items":[]}\n```'), {'items': []})


class M1RuleTests(unittest.TestCase):
    def setUp(self):
        self.m = metric(part([], [], 4), part([], [], 2))

    def test_b_loss_needs_two_roles(self):
        q = dict(axis='B', key='주소')
        for proof in [{}, dict(relation='owner', before='신청인', after='신청인'), dict(relation='header', before='7000', after='6000')]:
            self.assertEqual(guard(q, dict(decision='loss', evidence='근거', **proof))['decision'], 'unknown')
        ok = dict(decision='loss', evidence='근거', relation='owner', before='신청인 주소', after='대리인 주소')
        self.assertEqual(guard(q, ok)['decision'], 'loss')

    def test_no_double_penalty(self):
        box = dict(box=[10, 10, 40, 30], id='a', page=1)
        m = adjudicate(self.m, [dict(axis=a, src=box, gen=box, key='이름', reason='test') for a in 'AB'])
        self.assertEqual((m['defects'], m['B']['defects']), (1, 0))

    def test_fixed_edge_requires_stationary_body(self):
        def pg():
            im = np.full((100, 120), 255, np.uint8)
            im[10:70, 5:35] = 180
            im[15:25, 55:65] = 0
            return dict(_gray=im, blocks=[dict(cells=[[38, 10, 110, 35], [38, 39, 110, 64]])])
        a, b = pg(), pg()

        def cell(i, y):
            return dict(kind='cell', page=1, id=i, text=i, box=[5, y, 35, y + 25])
        x, y = '소속', '역할'
        m = dict(graph=dict(src=dict(nodes=[cell(x, 10), cell(y, 39)]), gen=dict(nodes=[cell(y, 10), cell(x, 39)])),
                 transport=dict(pairs=[[x, x, 1], [y, y, 1]]))
        c = dict(key=x, other=y, swapped=[x, y], src=dict(box=[5, 10, 35, 64]), gen=dict(box=[5, 10, 35, 64]))
        self.assertTrue(fixed_bindings([a], [b], m, c))
        b['_gray'][15:25, 55:65] = 255
        self.assertFalse(fixed_bindings([a], [b], m, c))


class ModelTests(unittest.TestCase):
    def test_settings(self):
        self.assertEqual(model.settings({})['backend'], 'local')
        self.assertEqual(model.settings(dict(backend='relay'))['backend'], 'relay')
        def load(url):
            return model.settings(dict(backend='openai_compatible', openai_compatible=dict(base_url=url, model='m')))
        self.assertEqual(load('http://192.168.3.5:80/v1')['model'], 'm')
        for url in ['http://localhost/v1', 'https://8.8.8.8/v1', 'http://169.254.169.254/v1',
                    'http://x@10.0.0.1/v1', 'http://127.0.0.1/path']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                load(url)
        with self.assertRaises(ValueError):
            model.settings(dict(backend='paddle'))

    def test_relay_waits_then_reads_the_answer(self):
        cache = Path(tempfile.mkdtemp())
        cfg = model.settings(dict(backend='relay'))
        with self.assertRaises(model.Pending) as wait:
            model.ask(cfg, 'rules', 'prompt', [np.zeros((4, 4), np.uint8)], cache)
        folder = Path(str(wait.exception))
        self.assertTrue((folder / 'request.md').exists() and (folder / 'image1.png').exists())
        (folder / 'response.txt').write_text('{"items":[]}', encoding='utf-8')
        text, usage = model.ask(cfg, 'rules', 'prompt', [np.zeros((4, 4), np.uint8)], cache)
        self.assertEqual((text, usage['cached']), ('{"items":[]}', True))

    def test_openai_compatible_request(self):
        seen = {}

        class Server(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.update(path=self.path, body=json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                reply = json.dumps(dict(usage=dict(prompt_tokens=7, completion_tokens=3),
                                        choices=[dict(finish_reason='stop', message=dict(content='{"items":[]}'))])).encode()
                self.send_response(200)
                self.send_header('Content-Length', str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, *args):
                pass
        server = HTTPServer(('127.0.0.1', 0), Server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        cfg = model.settings(dict(backend='openai_compatible', openai_compatible=dict(
            base_url=f'http://127.0.0.1:{server.server_port}/v1', model='deepseek_v41',
            extra_body=dict(chat_template_kwargs=dict(enable_thinking=False)))))
        cache = Path(tempfile.mkdtemp())
        text, usage = model.ask(cfg, 'rules', 'prompt', [np.zeros((4, 4), np.uint8)], cache)
        self.assertEqual(seen['path'], '/v1/chat/completions')
        self.assertEqual(seen['body']['chat_template_kwargs'], dict(enable_thinking=False))
        self.assertTrue(seen['body']['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/png;base64,'))
        self.assertEqual((usage['input_tokens'], usage['output_tokens']), (7, 3))
        self.assertTrue(model.ask(cfg, 'rules', 'prompt', [np.zeros((4, 4), np.uint8)], cache)[1]['cached'])


class JudgeReviewTests(unittest.TestCase):
    def test_review_through_the_relay(self):
        cache = Path(tempfile.mkdtemp())
        cfg = model.settings(dict(backend='relay'))
        rules = dict(REVIEW, batch=8)

        def run():
            data = dict(metrics=dict(M2=m2_with_review()), observations=dict(src=[page()], gen=[page()]), issues=[])
            audit = dict(calls=0, cached=0, pending=0, failed=0, input_tokens=0, output_tokens=0, seconds=0)
            engine._review(data, 'M2', [], cfg, rules, cache, audit)
            return data['metrics']['M2'], audit
        m, audit = run()
        self.assertEqual((m['verification']['status'], audit['pending'], m['score']), ('pending', 1, 1.0))
        folder = next(cache.iterdir())
        (folder / 'response.txt').write_text(json.dumps(dict(items=[
            dict(id=1, decision='loss', evidence='G에 표가 없다'), dict(id=2, decision='unknown', evidence='흐림')])),
            encoding='utf-8')
        m, audit = run()
        self.assertEqual((m['verification']['status'], audit['cached']), ('answered', 1))
        label = next(r for r in m['A']['review'] if r.get('key') == '성명')
        self.assertEqual((m['A']['defects'], m['B']['defects'], label['decision']), (3, 4, 'unknown'))


    def test_malformed_answer_is_asked_again_once(self):
        cache = Path(tempfile.mkdtemp())
        cfg = model.settings(dict(backend='relay'))
        data = dict(metrics=dict(M2=m2_with_review()), observations=dict(src=[page()], gen=[page()]), issues=[])
        audit = dict(calls=0, cached=0, pending=0, failed=0, input_tokens=0, output_tokens=0, seconds=0)
        with self.assertRaises(model.Pending) as first:
            prompt, images = qa.request(qa.collect('M2', data['metrics']['M2']), [page()], [page()])
            model.ask(cfg, qa.RULES, prompt, images, cache)
        (Path(str(first.exception)) / 'response.txt').write_text('{"items":[{"id":1}]}', encoding='utf-8')
        engine._review(data, 'M2', [], cfg, dict(REVIEW), cache, audit)
        v = data['metrics']['M2']['verification']
        self.assertEqual((v['status'], v['attempts'], audit['pending']), ('pending', 1, 1))
        again = Path(v['waiting'][0]) / 'request.md'
        self.assertIn('형식이 맞지 않았다', again.read_text(encoding='utf-8'))


class SchemaTests(unittest.TestCase):
    def test_only_names_ocr_found_are_kept(self):
        keys = {'성명', '주민등록번호', '신청인정보'}
        self.assertEqual(schema.match('성 명', keys), '성명')
        self.assertEqual(schema.match('주민등록 번호', keys), '주민등록번호')
        self.assertIsNone(schema.match('여권번호', keys))

    def test_extract_through_cache(self):
        cache = Path(tempfile.mkdtemp())
        cfg = model.settings(dict(backend='relay'))
        with self.assertRaises(model.Pending) as wait:
            schema.extract([page()], cfg, cache)
        (Path(str(wait.exception)) / 'response.txt').write_text(
            '{"fields":["성명","전화번호"],"roles":[]}', encoding='utf-8')
        fields, roles, record = schema.extract([page()], cfg, cache)
        self.assertEqual((fields, record['rejected']), (['성명'], ['전화번호']))

    def test_recording_names_the_rule(self):
        from astra_eval.core.labels import recording
        with recording() as hits, vocabulary(['직업'], []):
            is_field('주민등록번호'), is_field('직업'), is_field('안내문'), is_role('신청인정보')
        self.assertEqual(hits, dict(fields={'주민등록번호': "접미사 '번호'", '직업': '서식 스키마'},
                                    roles={'신청인정보': "역할 '신청인'"}))

    def test_vocabulary_extends_both_checks_only_inside(self):
        self.assertFalse(is_field('직업'))
        with vocabulary(['직업'], ['송금인']):
            self.assertTrue(is_field('직업') and is_role('송금인') and is_role('송금인정보'))
        self.assertFalse(is_field('직업') or is_role('송금인'))


if __name__ == '__main__':
    unittest.main()
