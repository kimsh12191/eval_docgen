"""The single-pair CLI applies the same M1 pipeline as report.combined by default."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import astra


def fake_result():
    axis = dict(score=1.0, status='measured', defects=0, events=[], review=[], observed=1)
    metric = dict(score=1.0, status='measured', defects=0, A=dict(axis), B=dict(axis), matches=[])
    return dict(metrics={k: dict(metric) for k in ('M1', 'M2', 'M3')}, issues=[], observations={})


class EntryTests(unittest.TestCase):
    def call(self, **options):
        engine = mock.Mock(calls=0)
        engine.name = 'windows'
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(astra, 'ocr_settings', return_value=dict(backend='windows')), \
                mock.patch.object(astra, 'make_ocr', return_value=engine), \
                mock.patch.object(astra, 'paths', side_effect=lambda p: [p]), \
                mock.patch.object(astra, 'observe_pair', return_value=([], [])), \
                mock.patch.object(astra, 'evaluate', return_value=fake_result()), \
                mock.patch('report.pair.render'), \
                mock.patch('astra_eval.m1.verification.apply', return_value={}) as apply, \
                mock.patch('builtins.print'):
            astra.run(Path('src.png'), Path('gen.png'), Path(out), **options)
        return apply

    def test_enhancement_is_default(self):
        apply = self.call()
        apply.assert_called_once()
        self.assertIsNone(apply.call_args.args[1])

    def test_base_only(self):
        self.call(m1_base=True).assert_not_called()

    def test_base_conflicts_with_model(self):
        with self.assertRaises(ValueError):
            astra.run(Path('a'), Path('b'), Path('c'), m1_base=True, deepseek_config=Path('x.json'))


if __name__ == '__main__':
    unittest.main()
