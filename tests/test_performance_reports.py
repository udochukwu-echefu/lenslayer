import json
import tempfile
import unittest
from pathlib import Path

from scripts.performance_reports import style_reports


class PerformanceReportsTests(unittest.TestCase):
    def test_visual_evidence_requires_complete_traces_and_matching_styles(self):
        fixture = (Path(__file__).parents[1] / "docs/performance/evidence/startup"
                   / "mobile-pair-before/fixture-traces.json")
        visuals = json.loads(fixture.read_text())["visuals"]
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            report = folder / "fixture-traces.json"
            report.write_text('{"visuals":[]}')
            with self.assertRaisesRegex(ValueError, "visuals"):
                style_reports(folder)

            report.write_text(json.dumps({"visuals": visuals}))
            with self.assertRaisesRegex(ValueError, "inventory"):
                style_reports(folder)
            for item in visuals:
                route = item["route"].strip("/").replace("/", "-")
                (folder / f"{route}-{item['width']}-{item['theme']}.styles.json").write_text("[]")
            self.assertEqual(len(style_reports(folder)), 28)
            (folder / "unexpected.styles.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "inventory"):
                style_reports(folder)
