"""Verify that moved command files still load their shared schema and prompts."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "legacy/code/docgen_eval_scripts"
sys.path.insert(0, str(SCRIPTS))


class RelocatedCommands(unittest.TestCase):
    def test_score_and_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "result.json"
            reference = ROOT / "legacy/experiments/u2/reads/reference_emp.json"
            for script, arguments in (
                ("score7.py", ["--reference", str(reference), "--candidate", str(reference)]),
                ("read.py", ["--catalog-only", "--reference", str(reference), "--images", "unused"]),
            ):
                with self.subTest(script=script):
                    result = subprocess.run(
                        [sys.executable, str(SCRIPTS / script), *arguments, "--output", str(output)],
                        cwd=ROOT, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    data = json.loads(output.read_text())
                    if script == "score7.py":
                        self.assertEqual(data["M1_field_preservation"]["score"], 1)
                    else:
                        self.assertIn("fields", data)

    def test_reader_loads_relocated_prompt(self):
        import read
        reference = ROOT / "legacy/experiments/u2/reads/reference_emp.json"
        doc = json.loads(reference.read_text())
        response = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(doc)}}]}
        prompt = (SCRIPTS.parent / "references/reader_prompt.md").read_text()
        image = ROOT / "datasets/paired/v9/gov_tax_cert/example_x1.png"
        with tempfile.TemporaryDirectory() as directory:
            argv = ["read.py", "--images", str(image), "--model", "local-test",
                    "--output", str(Path(directory) / "read.json")]
            with patch.object(sys, "argv", argv), patch.object(
                read, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())
            ) as request:
                read.main()
            payload = json.loads(request.call_args.args[0].data)
            self.assertEqual(payload["messages"][0]["content"][0]["text"], prompt)
