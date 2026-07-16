from __future__ import annotations

import math
from dataclasses import asdict, dataclass


STT_INR_PER_HOUR = 30.0
REST_LIMITS_RPM = {"Starter": 60, "Pro": 100, "Business": 4_000}
PRICING_SOURCE = "https://docs.sarvam.ai/api-reference-docs/pricing"
LIMITS_SOURCE = "https://docs.sarvam.ai/api/ratelimits"
SNAPSHOT_DATE = "2026-07-16"


@dataclass(slots=True)
class UsageEstimate:
    requests: int
    average_audio_seconds: float
    billed_seconds_per_request: int
    total_audio_hours: float
    estimated_cost_inr: float
    peak_requests_per_minute: int
    minimum_plan_by_rate_limit: str
    assumptions: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def minimum_plan(peak_requests_per_minute: int) -> str:
    for plan, limit in REST_LIMITS_RPM.items():
        if peak_requests_per_minute <= limit:
            return plan
    return "Enterprise/custom limits"


def estimate_usage(
    requests: int, average_audio_seconds: float, peak_rpm: int
) -> UsageEstimate:
    if requests < 0 or average_audio_seconds < 0 or peak_rpm < 0:
        raise ValueError("Usage inputs cannot be negative")
    billed_seconds = math.ceil(average_audio_seconds)
    total_seconds = requests * billed_seconds
    total_hours = total_seconds / 3_600
    return UsageEstimate(
        requests=requests,
        average_audio_seconds=average_audio_seconds,
        billed_seconds_per_request=billed_seconds,
        total_audio_hours=round(total_hours, 4),
        estimated_cost_inr=round(total_hours * STT_INR_PER_HOUR, 2),
        peak_requests_per_minute=peak_rpm,
        minimum_plan_by_rate_limit=minimum_plan(peak_rpm),
        assumptions=[
            f"Pricing snapshot {SNAPSHOT_DATE}: Speech to Text ₹{STT_INR_PER_HOUR:g}/hour.",
            "Sarvam bills audio per second and rounds each request up to the nearest second.",
            "Plan recommendation uses published REST request limits, not concurrency or account-specific limits.",
            "Credits, taxes, negotiated enterprise pricing, retries, and non-STT APIs are excluded.",
        ],
    )
