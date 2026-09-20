import json
import tempfile
import unittest
from pathlib import Path
import subprocess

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

    def test_unsafe_incident_ids_are_rejected_before_writing(self):
        for identifier in ["../escape", "/absolute", "nested/name", "..\\escape", "", ".", "x" * 101]:
            with self.subTest(identifier=identifier), tempfile.TemporaryDirectory() as directory:
                self.diagnosis.incident.incident_id = identifier
                with self.assertRaisesRegex(ValueError, "incident_id"):
                    write_reports(self.diagnosis, directory)
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_reproduction_treats_shell_metacharacters_as_literal_data(self):
        raw = dict(DEMO_INCIDENT, audio_file='recording$(printf injected).wav', model="model'$(printf injected)")
        command = diagnose(Incident.from_dict(raw)).reproduction_curl
        # A shell function captures arguments; no curl process or network is used.
        result = subprocess.run(
            ["sh", "-c", 'curl() { printf "%s\\n" "$@"; }\n' + command],
            env={"SARVAM_API_KEY": "test-only"}, capture_output=True, text=True, check=True,
        )
        self.assertIn("file=@recording$(printf injected).wav", result.stdout)
        self.assertIn("model=model'$(printf injected)", result.stdout)
        self.assertIn("api-subscription-key: test-only", result.stdout)

    def test_reproduction_removes_windows_audio_directory(self):
        raw = dict(DEMO_INCIDENT, audio_file=r"C:\private\customer\sample.wav")
        command = diagnose(Incident.from_dict(raw)).reproduction_curl
        self.assertIn("file=@sample.wav", command)
        self.assertNotIn("private", command)

    def test_offline_diagnosis_does_not_claim_live_reproduction(self):
        self.assertNotIn("We reproduced", self.diagnosis.customer_update)
        self.assertIn("supplied", self.diagnosis.customer_update)


if __name__ == "__main__":
    unittest.main()
