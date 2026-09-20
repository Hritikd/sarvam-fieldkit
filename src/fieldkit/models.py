from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any


@dataclass(slots=True)
class Incident:
    incident_id: str
    occurred_at: str
    customer: str
    use_case: str
    endpoint: str = "/speech-to-text"
    model: str = "saaras:v3"
    mode: str = "transcribe"
    language_code: str = "unknown"
    audio_file: str = "sample.wav"
    audio_seconds: float | None = None
    expected_transcript: str = ""
    observed_transcript: str = ""
    critical_terms: list[str] = field(default_factory=list)
    http_status: int = 200
    error_code: str | None = None
    error_message: str | None = None
    request_id: str | None = None
    latency_ms: float | None = None
    detected_language_code: str | None = None
    language_probability: float | None = None
    notes: str = ""

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Incident":
        allowed = {item.name for item in cls.__dataclass_fields__.values()}
        unknown = sorted(set(raw) - allowed)
        if unknown:
            raise ValueError(f"Unknown incident fields: {', '.join(unknown)}")
        incident = cls(**raw)
        incident.validate()
        return incident

    def validate(self) -> None:
        # This identifier becomes the report filename on every supported platform.
        if not isinstance(self.incident_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", self.incident_id
        ):
            raise ValueError(
                "incident_id must be 1-100 letters, digits, underscores or hyphens, "
                "starting with a letter or digit"
            )
        if self.mode not in {
            "transcribe",
            "translate",
            "verbatim",
            "translit",
            "codemix",
        }:
            raise ValueError(f"Unsupported Saaras v3 mode: {self.mode}")
        if self.audio_seconds is not None and self.audio_seconds < 0:
            raise ValueError("audio_seconds cannot be negative")
        if not 100 <= self.http_status <= 599:
            raise ValueError("http_status must be a valid HTTP status")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Finding:
    code: str
    severity: str
    category: str
    summary: str
    evidence: str
    next_action: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class Diagnosis:
    incident: Incident
    primary_classification: str
    retryable: bool
    metrics: dict[str, Any]
    findings: list[Finding]
    reproduction_curl: str
    customer_update: str
    engineering_escalation: str
    limitations: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "incident": self.incident.to_dict(),
            "primary_classification": self.primary_classification,
            "retryable": self.retryable,
            "metrics": self.metrics,
            "findings": [finding.to_dict() for finding in self.findings],
            "reproduction_curl": self.reproduction_curl,
            "customer_update": self.customer_update,
            "engineering_escalation": self.engineering_escalation,
            "limitations": self.limitations,
        }
