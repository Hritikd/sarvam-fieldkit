from __future__ import annotations

import re
import shlex

from typing import Any

from .metrics import (
    character_error_rate,
    critical_term_recall,
    numeral_preservation,
    script_distribution,
    word_error_rate,
)
from .models import Diagnosis, Finding, Incident


RETRYABLE_STATUSES = {429, 500, 503}


def classify_api_failure(incident: Incident) -> tuple[str, bool, Finding]:
    status = incident.http_status
    code = incident.error_code or "unknown_error"
    evidence = f"HTTP {status}; error.code={code}"

    if status == 403 and code == "invalid_api_key_error":
        return (
            "integration/authentication",
            False,
            Finding(
                "invalid_api_key",
                "critical",
                "integration",
                "Authentication failed.",
                evidence,
                "Verify the api-subscription-key and environment; do not retry unchanged credentials.",
            ),
        )
    if status in {400, 413, 422}:
        return (
            "integration/request-validation",
            False,
            Finding(
                "invalid_request",
                "high",
                "integration",
                "The request is invalid for the endpoint.",
                evidence,
                "Compare endpoint, model, mode, field names, file duration, and format with the current API reference.",
            ),
        )
    if status == 429 and code == "insufficient_quota_error":
        return (
            "commercial/quota",
            False,
            Finding(
                "quota_exhausted",
                "critical",
                "commercial",
                "The account has exhausted credits.",
                evidence,
                "Add credits or upgrade the account; exponential backoff cannot repair exhausted quota.",
            ),
        )
    if status in {429, 503} and code == "rate_limit_exceeded_error":
        return (
            "capacity/rate-limit",
            True,
            Finding(
                "rate_limited",
                "high",
                "capacity",
                "The request exceeded available API capacity.",
                evidence,
                "Retry with exponential backoff and jitter; review account-level rate limits and burst behavior.",
            ),
        )
    if status in {500, 503}:
        return (
            "service/transient",
            True,
            Finding(
                "transient_service_error",
                "high",
                "service",
                "Sarvam returned a transient server failure.",
                evidence,
                "Retry with bounded exponential backoff; retain request ID and timestamp for support if persistent.",
            ),
        )
    return (
        "unknown/api-failure",
        status in RETRYABLE_STATUSES,
        Finding(
            "unclassified_api_error",
            "high",
            "unknown",
            "The API request failed with an unclassified response.",
            evidence,
            "Preserve the full sanitized response, request ID, timestamp, and minimal reproduction before escalating.",
        ),
    )


def _quality_findings(incident: Incident, metrics: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    wer = metrics["word_error_rate"]
    if not incident.observed_transcript.strip():
        findings.append(
            Finding(
                "empty_transcript",
                "critical",
                "model-quality",
                "The API returned an empty transcript.",
                "HTTP succeeded but observed_transcript is empty.",
                "Reproduce with the original audio; verify audible speech, duration, format, and request ID before escalating.",
            )
        )
    elif wer is not None and wer >= 0.3:
        findings.append(
            Finding(
                "high_word_error_rate",
                "high",
                "model-quality",
                "Transcript divergence is high for this labelled sample.",
                f"WER={wer:.3f} on one customer-provided utterance.",
                "Re-run the same sample, add nearby examples, and segment errors into substitutions, deletions, and insertions.",
            )
        )

    missing_terms = metrics["missing_critical_terms"]
    if missing_terms:
        findings.append(
            Finding(
                "critical_term_loss",
                "critical",
                "customer-impact",
                "Commercially important terms were lost.",
                f"Missing critical terms: {', '.join(missing_terms)}.",
                "Do not judge only by aggregate WER; reproduce and escalate the term-level deletion with customer impact.",
            )
        )

    missing_numbers = metrics["missing_numerals"]
    if missing_numbers:
        findings.append(
            Finding(
                "numeral_loss",
                "critical",
                "customer-impact",
                "Spoken numeric values were not preserved.",
                f"Missing numerals: {', '.join(missing_numbers)}.",
                "Test verbatim and transcribe modes; treat phone, amount, OTP, and identifier errors as high-risk.",
            )
        )

    expected_scripts = set(metrics["expected_script_distribution"])
    observed_scripts = set(metrics["observed_script_distribution"])
    if (
        incident.mode == "codemix"
        and len(expected_scripts) > 1
        and not expected_scripts.issubset(observed_scripts)
    ):
        findings.append(
            Finding(
                "script_drift",
                "high",
                "model-quality",
                "Code-mixed script structure was not preserved.",
                f"Expected scripts={sorted(expected_scripts)}; observed scripts={sorted(observed_scripts)}.",
                "Confirm mode=codemix and saaras:v3, then attach both transcript forms to the escalation.",
            )
        )

    if incident.detected_language_code and incident.language_code not in {
        "unknown",
        incident.detected_language_code,
    }:
        findings.append(
            Finding(
                "language_mismatch",
                "medium",
                "integration",
                "Detected language differs from the requested language.",
                f"requested={incident.language_code}; detected={incident.detected_language_code}.",
                "Retry once with language_code=unknown and once with the explicit expected BCP-47 code; compare outputs.",
            )
        )

    if incident.audio_seconds is not None and incident.audio_seconds > 30:
        findings.append(
            Finding(
                "rest_duration_exceeded",
                "high",
                "integration",
                "Audio exceeds the synchronous REST design limit.",
                f"audio_seconds={incident.audio_seconds:.2f}; REST limit=30 seconds.",
                "Use the Batch API for longer recordings instead of chunking blindly.",
            )
        )

    if incident.model != "saaras:v3":
        findings.append(
            Finding(
                "legacy_model",
                "medium",
                "integration",
                "The incident is not using the recommended Saaras v3 model.",
                f"model={incident.model}.",
                "Reproduce on saaras:v3 before attributing the behavior to the current model.",
            )
        )

    if not findings:
        findings.append(
            Finding(
                "no_material_gap",
                "info",
                "quality",
                "No material gap was detected by the configured checks.",
                "Configured transcript and business-critical checks passed for this sample.",
                "Do not generalize from one sample; add representative accents, noise, devices, and language patterns.",
            )
        )
    return findings


def _curl(incident: Incident) -> str:
    # Treat incident content as shell data; only the API-key placeholder expands.
    audio_basename = re.split(r"[/\\]", incident.audio_file)[-1]
    fields = [
        "curl -X POST https://api.sarvam.ai/speech-to-text",
        '  -H "api-subscription-key: $SARVAM_API_KEY"',
        "  -F " + shlex.quote(f"file=@{audio_basename}"),
        "  --form-string " + shlex.quote(f"model={incident.model}"),
        "  --form-string " + shlex.quote(f"mode={incident.mode}"),
        "  --form-string " + shlex.quote(f"language_code={incident.language_code}"),
    ]
    return " \\\n".join(fields)


def _customer_update(
    incident: Incident, classification: str, findings: list[Finding]
) -> str:
    top = findings[0]
    request_reference = (
        f" Request ID: {incident.request_id}." if incident.request_id else ""
    )
    return (
        f"We reviewed the supplied {incident.use_case} incident and classified it as {classification}. "
        f"The most important finding is: {top.summary} {top.evidence}{request_reference} "
        f"Next action: {top.next_action} "
        "This is evidence from one incident, so we are not generalising it to overall model quality."
    )


def _engineering_escalation(
    incident: Incident, metrics: dict[str, Any], findings: list[Finding]
) -> str:
    finding_lines = "\n".join(
        f"- [{finding.severity}] {finding.code}: {finding.evidence}"
        for finding in findings
    )
    return (
        f"Incident: {incident.incident_id}\n"
        f"Customer/use case: {incident.customer} — {incident.use_case}\n"
        f"Request: POST {incident.endpoint}; model={incident.model}; mode={incident.mode}; "
        f"language_code={incident.language_code}; audio_seconds={incident.audio_seconds}\n"
        f"Request ID / latency: {incident.request_id or 'not captured'} / {incident.latency_ms or 'not captured'} ms\n"
        f"Expected: {incident.expected_transcript}\n"
        f"Observed: {incident.observed_transcript}\n"
        f"WER/CER: {metrics.get('word_error_rate')} / {metrics.get('character_error_rate')}\n"
        f"Findings:\n{finding_lines}\n"
        "Reproduction: use the attached curl template and original permitted audio. "
        "Please confirm whether the behavior reproduces and return a tracking reference or recommended workaround."
    )


def diagnose(incident: Incident) -> Diagnosis:
    incident.validate()
    metrics: dict[str, Any] = {
        "word_error_rate": word_error_rate(
            incident.expected_transcript, incident.observed_transcript
        ),
        "character_error_rate": character_error_rate(
            incident.expected_transcript, incident.observed_transcript
        ),
    }
    critical_recall, missing_terms = critical_term_recall(
        incident.critical_terms, incident.observed_transcript
    )
    numeral_recall, missing_numerals = numeral_preservation(
        incident.expected_transcript, incident.observed_transcript
    )
    metrics.update(
        {
            "critical_term_recall": critical_recall,
            "missing_critical_terms": missing_terms,
            "numeral_recall": numeral_recall,
            "missing_numerals": missing_numerals,
            "expected_script_distribution": script_distribution(
                incident.expected_transcript
            ),
            "observed_script_distribution": script_distribution(
                incident.observed_transcript
            ),
        }
    )

    if incident.http_status >= 400 or incident.error_code:
        classification, retryable, finding = classify_api_failure(incident)
        findings = [finding]
    else:
        findings = _quality_findings(incident, metrics)
        retryable = False
        primary = findings[0]
        classification = f"{primary.category}/{primary.code}"

    return Diagnosis(
        incident=incident,
        primary_classification=classification,
        retryable=retryable,
        metrics=metrics,
        findings=findings,
        reproduction_curl=_curl(incident),
        customer_update=_customer_update(incident, classification, findings),
        engineering_escalation=_engineering_escalation(incident, metrics, findings),
        limitations=[
            "One incident cannot establish aggregate model quality or language-wide performance.",
            "WER and CER do not fully capture semantic correctness or customer impact.",
            "Reference transcripts must be independently reviewed; noisy labels create misleading metrics.",
            "Pricing and rate-limit values are a dated documentation snapshot; verify the dashboard before commitments.",
        ],
    )
