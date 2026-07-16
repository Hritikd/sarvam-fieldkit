import unittest

from fieldkit.demo_data import DEMO_INCIDENT
from fieldkit.diagnostics import diagnose
from fieldkit.models import Incident


class DiagnosisTests(unittest.TestCase):
    def test_demo_prioritizes_customer_impact(self):
        result = diagnose(Incident.from_dict(DEMO_INCIDENT.copy()))
        self.assertEqual(
            result.primary_classification, "customer-impact/critical_term_loss"
        )
        codes = [finding.code for finding in result.findings]
        self.assertIn("critical_term_loss", codes)
        self.assertIn("numeral_loss", codes)
        self.assertFalse(result.retryable)

    def test_invalid_key_is_not_retryable(self):
        raw = DEMO_INCIDENT.copy()
        raw.update(
            http_status=403, error_code="invalid_api_key_error", observed_transcript=""
        )
        result = diagnose(Incident.from_dict(raw))
        self.assertEqual(result.primary_classification, "integration/authentication")
        self.assertFalse(result.retryable)

    def test_rate_limit_is_retryable(self):
        raw = DEMO_INCIDENT.copy()
        raw.update(
            http_status=429,
            error_code="rate_limit_exceeded_error",
            observed_transcript="",
        )
        result = diagnose(Incident.from_dict(raw))
        self.assertEqual(result.primary_classification, "capacity/rate-limit")
        self.assertTrue(result.retryable)

    def test_quota_exhaustion_is_not_fixed_by_retry(self):
        raw = DEMO_INCIDENT.copy()
        raw.update(
            http_status=429,
            error_code="insufficient_quota_error",
            observed_transcript="",
        )
        result = diagnose(Incident.from_dict(raw))
        self.assertEqual(result.primary_classification, "commercial/quota")
        self.assertFalse(result.retryable)

    def test_long_audio_recommends_batch(self):
        raw = DEMO_INCIDENT.copy()
        raw.update(
            audio_seconds=31.0,
            expected_transcript="same",
            observed_transcript="same",
            critical_terms=[],
        )
        result = diagnose(Incident.from_dict(raw))
        self.assertIn(
            "rest_duration_exceeded", [finding.code for finding in result.findings]
        )

    def test_unknown_fields_fail_fast(self):
        raw = DEMO_INCIDENT.copy()
        raw["secret_key"] = "must-not-pass-through"
        with self.assertRaisesRegex(ValueError, "Unknown incident fields"):
            Incident.from_dict(raw)


if __name__ == "__main__":
    unittest.main()
