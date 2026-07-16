import json
import tempfile
import unittest

from fieldkit.demo_data import DEMO_INCIDENT
from fieldkit.diagnostics import diagnose
from fieldkit.models import Incident
from fieldkit.report import markdown_report, write_reports


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = diagnose(Incident.from_dict(DEMO_INCIDENT.copy()))

    def test_markdown_has_two_audience_outputs(self):
        report = markdown_report(self.diagnosis)
        self.assertIn("## Customer update", report)
        self.assertIn("## Research / engineering escalation", report)
        self.assertIn("$SARVAM_API_KEY", report)
        self.assertNotIn("we will do not", report)

    def test_reports_write_markdown_json_and_html(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = write_reports(self.diagnosis, directory)
            self.assertEqual(set(paths), {"markdown", "json", "html"})
            for path in paths.values():
                self.assertTrue(path.is_file())
            payload = json.loads(paths["json"].read_text())
            self.assertEqual(payload["incident"]["incident_id"], "kn-codemix-order-001")
            self.assertIn("<!doctype html>", paths["html"].read_text())


if __name__ == "__main__":
    unittest.main()
