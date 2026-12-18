"""Guard against research code leaking into inference or across metric boundaries."""
import ast
from importlib.util import resolve_name
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def imports(path):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    package = '.'.join(path.relative_to(ROOT).parent.parts)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (entry.name for entry in node.names)
        if isinstance(node, ast.ImportFrom):
            module = resolve_name('.' * node.level + (node.module or ''), package)
            yield from (module + '.' + entry.name for entry in node.names)


class ArchitectureTests(unittest.TestCase):
    def test_dependency_direction(self):
        files = [ROOT/'astra.py', *(ROOT/'astra_eval').rglob('*.py'), *(ROOT/'pipelines').rglob('*.py')]
        for path in files:
            location = path.relative_to(ROOT)
            for name in imports(path):
                parts = name.split('.')
                with self.subTest(file=str(location), dependency=name):
                    self.assertNotIn(parts[0], {'experiments', 'tests'})
                    self.assertNotEqual(parts[-1], '*')
                    if location.parts[0] != 'astra_eval':
                        continue
                    self.assertNotIn(parts[0], {'pipelines', 'astra'})
                    if parts[0] == 'astra_eval' and location.name != 'engine.py':
                        layer = location.parts[1].removesuffix('.py')
                        self.assertIn(parts[1], {layer, 'core'})

    def test_local_module_references(self):
        for folder in ('experiments', 'astra_eval', 'pipelines', 'tests'):
            for path in (ROOT/folder).rglob('*.py'):
                for name in imports(path):
                    parts = name.split('.')
                    if parts[0] not in {'experiments', 'astra_eval', 'pipelines', 'tests'}:
                        continue
                    # An import may end in an exported function or class.
                    module = ROOT.joinpath(*parts[:-1])
                    self.assertTrue(module.with_suffix('.py').exists() or (module/'__init__.py').exists(),
                                    f'{path.name} imports {name}')

