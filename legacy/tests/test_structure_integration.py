"""Exercise CLI wiring on the 18 frozen v9 pairs and missing/partial input cases."""
import copy
import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "legacy/code/docgen_eval_scripts"
sys.path.insert(0, str(SCRIPTS))
import metrics7
from m4_geometry import score_bundle


def grid_reads():
    """Decode existing visual observations only; this does not reread images."""
    folder = ROOT / "legacy/experiments/m4_grid_v9"
    data = json.loads((folder / "grid_reads.json").read_text())
    axes = {}
    for line in (folder / "geometry_reads.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, x, y = line.split("|")
        axes[tuple(key.split())] = (list(map(int, x.split())), list(map(int, y.split())))
    documents = {}
    for form, models in data["documents"].items():
        documents[form] = {}
        for model, observation in models.items():
            tables = []
            for table_id, pattern in observation["tables"].items():
                grid = [[f"@{i}:{j}" if cell == "." else cell
                         for j, cell in enumerate(row.split())]
                        for i, row in enumerate(data["patterns"][pattern])]
                table = {"id": table_id, "grid": grid}
                if (form, model, table_id) in axes:
                    table["x_edges"], table["y_edges"] = axes[form, model, table_id]
                tables.append(table)
            documents[form][model] = {"complete": observation["complete"],
                                     "unknown_ids": observation["unknown"], "tables": tables}
    # The later remittance audit added six local regions beyond grid_reads.json.
    # Load those frozen literal observations without executing its output-writing script.
    tree = ast.parse((folder / "run_effective.py").read_text())
    supplemental = next(ast.literal_eval(node.value) for node in tree.body
                        if isinstance(node, ast.Assign) and any(
                            isinstance(target, ast.Name) and target.id == "S" for target in node.targets))
    for model, doc in documents["hana_remittance"].items():
        tables = {table["id"]: table for table in doc["tables"]}
        unknown = set(doc["unknown_ids"])
        for table_id, (grid, x, y, candidates) in supplemental.items():
            observation = (grid, x, y) if model == "example" else candidates.get(model)
            if observation is None:
                tables.pop(table_id, None)
                unknown.add(table_id)
            else:
                g, xx, yy = observation
                tables[table_id] = {"id": table_id, "grid": g, "x_edges": xx, "y_edges": yy}
                unknown.discard(table_id)
        unknown.add("beneficiary")
        doc["tables"] = list(tables.values())
        doc["unknown_ids"] = sorted(unknown)
    return documents


def empty_field_scope():
    # This test isolates structure wiring; no fields are claimed for a v9 document.
    return {"schema_version": 1, "complete": {k: True for k in ("fields", "tables", "regions")},
            "unknown_ids": {k: [] for k in ("fields", "tables", "regions")},
            "fields": [], "tables": [], "regions": []}


class StructureIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.fields = self.write("fields", empty_field_scope())
        self.base = ["--reference", self.fields, "--candidate", self.fields]

    def write(self, name, value):
        path = self.folder / (name + ".json")
        path.write_text(json.dumps(value))
        return str(path)

    def run_cli(self, script, arguments, valid=True):
        output = self.folder / (script + ".json")
        result = subprocess.run([sys.executable, str(SCRIPTS / script), *arguments,
                                 "--output", str(output)], cwd=ROOT, capture_output=True, text=True)
        if not valid:
            self.assertEqual(result.returncode, 2, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(output.read_text())

    def test_all_18_cli_pairs_equal_standalone_results(self):
        grids = grid_reads()
        layouts = json.loads((ROOT / "legacy/experiments/m6_layout_v9/reads.json").read_text())
        evidence = json.loads((ROOT / "legacy/experiments/m4_grid_v9/damage_evidence.json").read_text())
        count = 0
        for form, models in layouts.items():
            for model in models:
                if model == "example":
                    continue
                with self.subTest(form=form, model=model):
                    m4ref = self.write("m4ref", grids[form]["example"])
                    m4cand = self.write("m4cand", grids[form][model])
                    m6ref = self.write("m6ref", models["example"])
                    m6cand = self.write("m6cand", models[model])
                    damage = self.write("damage", evidence.get(form + "/" + model, {}))
                    m4 = self.run_cli("m4_geometry.py", ["--reference", m4ref, "--candidate", m4cand,
                                                         "--damage-evidence", damage])
                    m6 = self.run_cli("m6_layout.py", ["--reference", m6ref, "--candidate", m6cand])
                    combined = self.run_cli("score7.py", self.base + [
                        "--m4-reference", m4ref, "--m4-candidate", m4cand,
                        "--damage-evidence", damage, "--m6-reference", m6ref, "--m6-candidate", m6cand])
                    self.assertEqual(combined["M4_table_structure"], m4)
                    self.assertEqual(combined["M6_document_structure"], m6)
                    self.assertNotIn("legacy_m4_diagnostic", combined)
                    count += 1
        self.assertEqual(count, 18)

    def test_missing_structure_reads_are_not_run(self):
        result = self.run_cli("score7.py", self.base)
        for name in ("M4_table_structure", "M6_document_structure"):
            self.assertEqual(result[name]["status"], "not_run")
            self.assertIsNone(result[name]["score"])

    def test_unpaired_options_and_orphan_damage_are_rejected(self):
        for arguments in (["--m4-reference", self.fields], ["--m6-candidate", self.fields],
                          ["--damage-evidence", self.fields]):
            with self.subTest(arguments=arguments):
                self.run_cli("score7.py", self.base + arguments, valid=False)

    def test_no_axes_preserves_topology_but_geometry_stays_unknown(self):
        doc = {"complete": True, "unknown_ids": [], "tables": [{"id": "t", "grid": [["a"]]}]}
        result = score_bundle(doc, doc)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["topology"]["score"], 1)
        self.assertIsNone(result["geometry"]["score"])
        self.assertNotIn("effective", result)

    def test_damage_is_separate_from_reader_uncertainty(self):
        doc = {"complete": True, "unknown_ids": [], "tables": [
            {"id": "t", "grid": [["a"]], "x_edges": [0, 1], "y_edges": [0, 1]}]}
        damaged = score_bundle(doc, doc, {"t": "visible boundary clipped"})
        self.assertEqual(damaged["geometry"]["score"], 1)
        self.assertEqual(damaged["effective"]["geometry"]["score"], 0)
        self.assertEqual(damaged["effective"]["tables"]["t"]["status"], "confirmed_damage")
        unread = {"complete": True, "unknown_ids": ["t"], "tables": []}
        result = score_bundle(doc, unread, {})
        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["geometry"]["score"])
        self.assertEqual(result["effective"]["geometry"]["upper"], 1)
        self.assertEqual(result["effective"]["tables"]["t"]["status"], "reader_unknown")

    def test_partial_m6_is_not_promoted_to_complete(self):
        layout = {"complete": True, "pages": [{"regions": [
            {"type": "table", "bbox": [10, 10, 90, 90]}]}]}
        partial = copy.deepcopy(layout)
        partial["complete"] = False
        fields = empty_field_scope()
        result = metrics7.score_all(fields, fields, m6_reference=layout, m6_candidate=partial)
        self.assertEqual(result["M6_document_structure"]["status"], "partial")
        self.assertIsNone(result["M6_document_structure"]["score"])
