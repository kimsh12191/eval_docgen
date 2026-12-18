"""The single-pair CLI reads one config file and judges the pair like report.combined."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import astra
from astra_eval.core.config import REVIEW


def settings(backend='local'):
    return dict(path=None, ocr=dict(backend='windows'), model=dict(backend=backend, model=backend),
                review=dict(REVIEW), schema=dict(enabled=False))


def fake_result():
    axis = dict(score=1.0, status='measured', defects=0, events=[], review=[], observed=1)
    metric = dict(score=1.0, score_low=1.0, status='measured', defects=0, A=dict(axis), B=dict(axis), matches=[])
    audit = dict(calls=0, cached=0, pending=0, failed=0, input_tokens=0, output_tokens=0)
    return dict(metrics={k: dict(metric) for k in ('M1', 'M2', 'M3')}, issues=[], observations={}, model=audit)


class EntryTests(unittest.TestCase):
    def call(self, config=settings(), **options):
        engine = mock.Mock(calls=0)
        engine.name = 'windows'
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(astra, 'load', return_value=config), \
                mock.patch.object(astra, 'make_ocr', return_value=engine), \
                mock.patch.object(astra, 'paths', side_effect=lambda p: [p]), \
                mock.patch.object(astra, 'observe_pair', return_value=([], [])), \
                mock.patch.object(astra, 'judge', return_value=fake_result()) as judge, \
                mock.patch('report.pair.render'), \
                mock.patch('builtins.print'):
            astra.run(Path('src.png'), Path('gen.png'), Path(out), **options)
        return judge

    def test_enhancement_is_default(self):
        judge = self.call()
        judge.assert_called_once()
        self.assertFalse(judge.call_args.kwargs['m1_base'])
        self.assertEqual(judge.call_args.kwargs['cache'].name, 'model')

    def test_base_only(self):
        self.assertTrue(self.call(m1_base=True).call_args.kwargs['m1_base'])

    def test_base_conflicts_with_model(self):
        with self.assertRaises(ValueError):
            self.call(config=settings('relay'), m1_base=True)


if __name__ == '__main__':
    unittest.main()
