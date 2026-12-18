"""OCR backend selection and the internal OCR response format."""
import json
import socket
import tempfile
import threading
import unittest
import unittest.mock
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np

from astra_eval.core import ocr, vision


def word(text, x0, y0, x1, y1, confidence=0.999, line=0):
    vertices = [dict(x=x0, y=y0), dict(x=x1, y=y0), dict(x=x1, y=y1), dict(x=x0, y=y1)]
    return dict(text=text, confidence=confidence, line_num=line,
                bounding=dict(shape='rectangle', vertices=vertices))


# The shape the in-house OCR returns: data.basicData is a list of lines, each a list of words.
RESPONSE = dict(filename='page.png', success='Y', data=dict(basicData=[
    [word('외환', 54, 46, 85, 61), word('업무', 96, 46, 128, 61), word('/', 146, 48, 153, 61),
     word('01', 171, 48, 190, 60)],
    [word('외화송금신청서', 55, 98, 286, 132, line=1), word('흐림', 300, 98, 330, 132, confidence=0.40, line=1)],
]))


class WordsTests(unittest.TestCase):
    def test_lines_become_words_in_page_pixels(self):
        found = ocr.words(RESPONSE)
        self.assertEqual([w['text'] for w in found], ['외환', '업무', '01', '외화송금신청서', '흐림'])
        self.assertEqual(found[0]['box'], [54, 46, 85, 61])
        self.assertEqual(found[3]['box'], [55, 98, 286, 132])

    def test_scaled_upload_is_mapped_back(self):
        self.assertEqual(ocr.words(RESPONSE, scale=2)[0]['box'], [27, 23, 42, 30])

    def test_low_confidence_words_can_be_dropped(self):
        self.assertNotIn('흐림', [w['text'] for w in ocr.words(RESPONSE, min_confidence=0.5)])

    def test_failure_is_an_error(self):
        with self.assertRaises(RuntimeError):
            ocr.words(dict(success='N', message='bad image'))


class SettingsTests(unittest.TestCase):
    def write(self, data):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(data, f)
        f.close()
        self.addCleanup(Path(f.name).unlink)
        return f.name

    def test_platform_default(self):
        self.assertEqual(ocr.settings(env={}, platform='nt'), dict(backend='windows'))
        with self.assertRaises(ValueError):
            ocr.settings(env={}, platform='posix')

    def test_internal_from_environment(self):
        cfg = ocr.settings(env=dict(INTERNAL_OCR_BASE_URL='http://10.0.0.5:30107/'), platform='posix')
        self.assertEqual(cfg, dict(backend='internal', base_url='http://10.0.0.5:30107', timeout=300.0,
                                   scale=1.0, min_confidence=0.0))

    def test_file_settings_win_over_environment(self):
        path = self.write(dict(ocr=dict(backend='internal', base_url='http://10.0.0.9:1', timeout_s=20, scale=2)))
        cfg = ocr.settings(path, env=dict(INTERNAL_OCR_BASE_URL='http://10.0.0.5:2'), platform='nt')
        self.assertEqual((cfg['base_url'], cfg['timeout'], cfg['scale']), ('http://10.0.0.9:1', 20.0, 2.0))

    def test_config_path_from_environment(self):
        path = self.write(dict(ocr=dict(backend='windows')))
        self.assertEqual(ocr.settings(env=dict(ASTRA_OCR_CONFIG=path), platform='nt'), dict(backend='windows'))

    def test_invalid_settings(self):
        with self.assertRaises(ValueError):
            ocr.settings(self.write(dict(openai_compatible={})), env={}, platform='nt')
        with self.assertRaises(ValueError):
            ocr.settings(self.write(dict(ocr=dict(backend='paddle'))), env={}, platform='nt')
        with self.assertRaises(ValueError):
            ocr.settings(self.write(dict(ocr=dict(backend='internal'))), env={}, platform='nt')
        with self.assertRaises(ValueError):
            ocr.settings(self.write(dict(ocr=dict(backend='windows'))), env={}, platform='posix')
        for url in ('http://사내OCR주소:포트', '10.0.0.5:30107', 'ftp://10.0.0.5'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                ocr.settings(env=dict(INTERNAL_OCR_BASE_URL=url), platform='posix')


class InternalServerTests(unittest.TestCase):
    def test_multipart_request_to_ocr_endpoint(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                seen.update(path=self.path, type=self.headers['Content-Type'], body=body)
                reply = json.dumps(RESPONSE).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, *args):
                pass

        server = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        engine = ocr.make(dict(backend='internal', base_url=f'http://127.0.0.1:{server.server_port}/',
                               timeout=10.0, scale=1.0, min_confidence=0.0))
        found = engine.read(np.full((40, 60), 255, np.uint8))
        engine.close()
        self.assertEqual(seen['path'], '/ocr')
        self.assertTrue(seen['type'].startswith('multipart/form-data; boundary='))
        self.assertIn(b'name="file"; filename="page.png"', seen['body'])
        self.assertIn(b'\x89PNG', seen['body'])
        self.assertEqual((engine.calls, len(found)), (1, 5))


class UnavailableTests(unittest.TestCase):
    def engine(self, port):
        engine = ocr.InternalOCR(f'http://127.0.0.1:{port}', timeout=5)
        engine.attempts, engine.wait = 2, 0
        return engine

    def test_unreachable_server_stops_the_run(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        engine = self.engine(port)
        with self.assertRaises(vision.OCRUnavailable):
            engine.read(np.full((20, 20), 255, np.uint8))
        self.assertEqual(engine.calls, 1)

    def test_wrong_endpoint_stops_the_run(self):
        class Missing(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(404)
                self.send_header('Content-Length', '0')
                self.end_headers()

            def log_message(self, *args):
                pass

        server = HTTPServer(('127.0.0.1', 0), Missing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with self.assertRaises(vision.OCRUnavailable):
            self.engine(server.server_port).read(np.full((20, 20), 255, np.uint8))

    def test_observe_passes_it_on_but_records_page_errors(self):
        page = Path(tempfile.mkdtemp()) / 'p.png'
        page.write_bytes(bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010800000000'
                                       '3a7e9b550000000a49444154789c63f80f00010101001b1a2d4d0000000049454e44ae426082'))
        down = unittest.mock.Mock(read=unittest.mock.Mock(side_effect=vision.OCRUnavailable('down')))
        with self.assertRaises(vision.OCRUnavailable):
            vision.observe(page, 1, down)
        broken = unittest.mock.Mock(read=unittest.mock.Mock(side_effect=RuntimeError('bad page')))
        self.assertEqual(vision.observe(page, 1, broken)['error'], 'bad page')


if __name__ == '__main__':
    unittest.main()
