from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .commercial import estimate_usage
from .demo_data import DEMO_INCIDENT
from .diagnostics import diagnose
from .models import Incident
from .report import write_reports
from .sarvam import SarvamAPIError, SarvamClient, wav_duration


def _load_incident(path: str | Path) -> Incident:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return Incident.from_dict(raw)


def _print_diagnosis(incident: Incident, output: str | Path) -> int:
    diagnosis = diagnose(incident)
    paths = write_reports(diagnosis, output)
    print(f"\n{incident.incident_id}")
    print(f"classification : {diagnosis.primary_classification}")
    print(f"retryable      : {str(diagnosis.retryable).lower()}")
    print(
        f"WER / CER      : {diagnosis.metrics['word_error_rate']} / {diagnosis.metrics['character_error_rate']}"
    )
    print("findings       :")
    for finding in diagnosis.findings:
        print(f"  - {finding.severity:8} {finding.code}: {finding.summary}")
    print("reports        :")
    for name, path in paths.items():
        print(f"  - {name:8} {path.resolve()}")
    return 0


def _diagnose_command(args: argparse.Namespace) -> int:
    return _print_diagnosis(_load_incident(args.incident), args.output)


def _demo_command(args: argparse.Namespace) -> int:
    return _print_diagnosis(Incident.from_dict(DEMO_INCIDENT.copy()), args.output)


def _cost_command(args: argparse.Namespace) -> int:
    estimate = estimate_usage(args.requests, args.seconds, args.peak_rpm)
    print(f"requests                 : {estimate.requests:,}")
    print(f"billed seconds/request   : {estimate.billed_seconds_per_request}")
    print(f"total audio hours        : {estimate.total_audio_hours:,.4f}")
    print(f"estimated STT cost       : ₹{estimate.estimated_cost_inr:,.2f}")
    print(f"minimum plan by peak RPM : {estimate.minimum_plan_by_rate_limit}")
    print("\nAssumptions:")
    for assumption in estimate.assumptions:
        print(f"- {assumption}")
    return 0


def _live_command(args: argparse.Namespace) -> int:
    try:
        client = SarvamClient(max_attempts=args.max_attempts)
        live = client.transcribe(
            args.audio,
            model=args.model,
            mode=args.mode,
            language_code=args.language_code,
        )
    except (ValueError, FileNotFoundError, RuntimeError, SarvamAPIError) as error:
        print(f"fieldkit: {error}", file=sys.stderr)
        return 2

    payload = live.payload
    incident = Incident(
        incident_id=args.incident_id,
        occurred_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        customer=args.customer,
        use_case=args.use_case,
        endpoint="/speech-to-text",
        model=args.model,
        mode=args.mode,
        language_code=args.language_code,
        audio_file=Path(args.audio).name,
        audio_seconds=wav_duration(args.audio),
        expected_transcript=args.reference,
        observed_transcript=payload.get("transcript", ""),
        critical_terms=args.critical_term,
        http_status=200,
        request_id=payload.get("request_id"),
        latency_ms=live.latency_ms,
        detected_language_code=payload.get("language_code"),
        language_probability=payload.get("language_probability"),
        notes="Generated from a live Sarvam API response; audio is not copied into the report directory.",
    )
    return _print_diagnosis(incident, args.output)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fieldkit",
        description="Turn a Sarvam speech incident into reproducible customer and research evidence.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser(
        "demo", help="Run the built-in Kannada-English incident without an API key."
    )
    demo.add_argument("--output", default="reports", help="Report output directory.")
    demo.set_defaults(func=_demo_command)

    diagnose_parser = subparsers.add_parser(
        "diagnose", help="Diagnose an incident JSON file."
    )
    diagnose_parser.add_argument("incident")
    diagnose_parser.add_argument(
        "--output", default="reports", help="Report output directory."
    )
    diagnose_parser.set_defaults(func=_diagnose_command)

    cost = subparsers.add_parser(
        "cost", help="Estimate Saaras REST cost and minimum plan by peak RPM."
    )
    cost.add_argument("--requests", type=int, required=True)
    cost.add_argument(
        "--seconds",
        type=float,
        required=True,
        help="Average audio seconds per request.",
    )
    cost.add_argument("--peak-rpm", type=int, required=True)
    cost.set_defaults(func=_cost_command)

    live = subparsers.add_parser(
        "live", help="Call live Saaras v3, then diagnose the response."
    )
    live.add_argument("audio")
    live.add_argument(
        "--reference", required=True, help="Human-reviewed ground-truth transcript."
    )
    live.add_argument(
        "--critical-term",
        action="append",
        default=[],
        help="Repeat for each must-preserve term.",
    )
    live.add_argument("--incident-id", default="live-sarvam-incident")
    live.add_argument("--customer", default="Interview demo customer")
    live.add_argument("--use-case", default="Multilingual speech transcription")
    live.add_argument("--model", default="saaras:v3")
    live.add_argument(
        "--mode",
        choices=["transcribe", "translate", "verbatim", "translit", "codemix"],
        default="transcribe",
    )
    live.add_argument("--language-code", default="unknown")
    live.add_argument("--max-attempts", type=int, default=3)
    live.add_argument("--output", default="reports")
    live.set_defaults(func=_live_command)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
