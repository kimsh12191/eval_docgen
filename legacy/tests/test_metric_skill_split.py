"""Relocation tests: standalone skills and legacy CLI/import compatibility."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / 'skills'
LEGACY = ROOT / 'legacy/code/docgen_eval_scripts'
LOCAL = SKILLS / 'docgen-m2-local/scripts'
GLOBAL = SKILLS / 'docgen-m3-global/scripts'


def grid():
    return {'complete': True, 'unknown_ids': [], 'tables': [
        {'id': 't', 'grid': [['a', 'a'], ['b', 'c']], 'x_edges': [0, 1, 2], 'y_edges': [0, 1, 2]}]}


def layout():
    return {'complete': True, 'pages': [{'regions': [{'type': 'table', 'bbox': [10, 10, 90, 50]}]}]}


class MetricSkillSplitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def cli(self, script, ref, cand, damage=None):
        for name, value in [('reference', ref), ('candidate', cand), ('damage', damage)]:
            (self.work / (name + '.json')).write_text(json.dumps(value), encoding='utf-8')
        out = self.work / 'out.json'
        args = [sys.executable, str(script), '--reference', str(self.work/'reference.json'),
                '--candidate', str(self.work/'candidate.json'), '--output', str(out)]
        if damage is not None:
            args += ['--damage-evidence', str(self.work/'damage.json')]
        subprocess.run(args, cwd=self.work, check=True, capture_output=True, text=True)
        return json.loads(out.read_text(encoding='utf-8'))

    def test_local_cli_compatibility(self):
        a = grid(); b = copy.deepcopy(a); b['tables'][0]['grid'][0] = ['x', 'y']
        for damage in (None, {}, {'t': 'controlled damage'}):
            old = self.cli(LEGACY/'m4_geometry.py', a, b, damage)
            new = self.cli(LOCAL/'m4_geometry.py', a, b, damage)
            self.assertEqual(old, new)
            self.assertLess(new['topology']['score'], 1)
            if damage:
                self.assertEqual(new['effective']['geometry']['score'], 0)

    def test_topology_cli_compatibility(self):
        a = grid()
        self.assertEqual(self.cli(LEGACY/'m4_grid.py', a, a), self.cli(LOCAL/'m4_grid.py', a, a))

    def test_local_partial_compatibility(self):
        a = grid(); b = copy.deepcopy(a); b['complete'] = False
        new = self.cli(LOCAL/'m4_geometry.py', a, b)
        self.assertEqual(new, self.cli(LEGACY/'m4_geometry.py', a, b))
        self.assertEqual(new['status'], 'partial')
        self.assertIsNone(new['geometry']['score'])

    def test_global_cli_compatibility(self):
        a = layout(); b = copy.deepcopy(a); b['pages'][0]['regions'][0]['bbox'] = [10, 20, 90, 60]
        new = self.cli(GLOBAL/'m6_layout.py', a, b)
        self.assertEqual(new, self.cli(LEGACY/'m6_layout.py', a, b))
        self.assertAlmostEqual(new['score'], .6)

    def test_global_partial_compatibility(self):
        a = layout(); b = copy.deepcopy(a); b['complete'] = False
        new = self.cli(GLOBAL/'m6_layout.py', a, b)
        self.assertEqual(new, self.cli(LEGACY/'m6_layout.py', a, b))
        self.assertIsNone(new['score'])

    def test_independent_bundles(self):
        local = self.work/'local'; glob = self.work/'global'
        shutil.copytree(LOCAL, local); shutil.copytree(GLOBAL, glob)
        self.assertEqual(self.cli(local/'m4_geometry.py', grid(), grid(), {})['geometry']['score'], 1)
        self.assertEqual(self.cli(glob/'m6_layout.py', layout(), layout())['score'], 1)

    def test_legacy_imports(self):
        script = ('import sys; sys.path.insert(0,sys.argv[1]); '
                  'from m4_grid import score_documents; from m4_geometry import score_bundle; '
                  'from m4_effective import effective_score; from m6_layout import compare_documents; '
                  'assert callable(score_documents) and callable(score_bundle) and callable(effective_score) and callable(compare_documents)')
        subprocess.run([sys.executable, '-c', script, str(LEGACY)], cwd=self.work, check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main()
