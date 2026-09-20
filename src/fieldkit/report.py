from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .commercial import LIMITS_SOURCE, PRICING_SOURCE
from .models import Diagnosis


def _display(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.4f}"
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, list):
        return ", ".join(map(str, value)) or "none"
    return str(value)


def markdown_report(diagnosis: Diagnosis) -> str:
    incident = diagnosis.incident
    finding_rows = "\n".join(
        f"| {finding.severity} | `{finding.code}` | {finding.summary} | {finding.next_action} |"
        for finding in diagnosis.findings
    )
    metric_rows = "\n".join(
        f"| `{name}` | {_display(value)} |" for name, value in diagnosis.metrics.items()
    )
    limitations = "\n".join(f"- {item}" for item in diagnosis.limitations)
    return f"""# FieldKit incident report — {incident.incident_id}

## Executive summary

**Classification:** `{diagnosis.primary_classification}`<br>
**Retryable unchanged:** `{str(diagnosis.retryable).lower()}`<br>
**Customer:** {incident.customer}<br>
**Use case:** {incident.use_case}

## Request snapshot

| Field | Value |
|---|---|
| Endpoint | `{incident.endpoint}` |
| Model | `{incident.model}` |
| Mode | `{incident.mode}` |
| Requested language | `{incident.language_code}` |
| Detected language | `{incident.detected_language_code or "n/a"}` |
| Audio duration | `{_display(incident.audio_seconds)} seconds` |
| HTTP status | `{incident.http_status}` |
| Error code | `{incident.error_code or "n/a"}` |
| Request ID | `{incident.request_id or "not captured"}` |
| Latency | `{_display(incident.latency_ms)} ms` |

## Transcript evidence

**Expected**

> {incident.expected_transcript or "Not supplied"}

**Observed**

> {incident.observed_transcript or "No transcript returned"}

## Metrics

| Metric | Value |
|---|---|
{metric_rows}

## Findings

| Severity | Code | Finding | Next action |
|---|---|---|---|
{finding_rows}

## Minimal reproduction

```bash
{diagnosis.reproduction_curl}
```

## Customer update

{diagnosis.customer_update}

## Research / engineering escalation

```text
{diagnosis.engineering_escalation}
```

## Evidence limits

{limitations}

## Commercial references

- [Sarvam pricing]({PRICING_SOURCE})
- [Sarvam credits and rate limits]({LIMITS_SOURCE})
"""


def html_report(diagnosis: Diagnosis, markdown: str | None = None) -> str:
    incident = diagnosis.incident
    finding_cards = "".join(
        f"<article class='finding {html.escape(finding.severity)}'><div><strong>{html.escape(finding.severity.upper())}</strong> · {html.escape(finding.category)}</div>"
        f"<h3>{html.escape(finding.summary)}</h3><p>{html.escape(finding.evidence)}</p>"
        f"<p class='action'>{html.escape(finding.next_action)}</p></article>"
        for finding in diagnosis.findings
    )
    metric_items = "".join(
        f"<div class='metric'><span>{html.escape(name.replace('_', ' '))}</span><strong>{html.escape(_display(value))}</strong></div>"
        for name, value in diagnosis.metrics.items()
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FieldKit · {html.escape(incident.incident_id)}</title>
<style>
:root{{--ink:#17211b;--muted:#66736b;--paper:#f5f3eb;--card:#fffdf7;--green:#177245;--red:#b33a3a;--amber:#a56a10}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 ui-sans-serif,system-ui,sans-serif}}
main{{max-width:1040px;margin:auto;padding:56px 24px}}header{{border-bottom:1px solid #d7d8cf;padding-bottom:30px}}
.eyebrow{{color:var(--green);font-weight:800;letter-spacing:.12em;text-transform:uppercase;font-size:12px}}h1{{font-size:clamp(38px,7vw,72px);line-height:1;margin:12px 0}}
.summary{{font-size:20px;max-width:760px;color:var(--muted)}}.pill{{display:inline-block;background:#def3e6;color:#0c5d36;padding:7px 12px;border-radius:999px;font-weight:700}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:26px 0}}.metric,.finding,.panel{{background:var(--card);border:1px solid #dfe1d8;border-radius:16px;padding:18px}}
.metric span{{display:block;color:var(--muted);font-size:13px;text-transform:capitalize}}.metric strong{{display:block;margin-top:6px;overflow-wrap:anywhere}}
h2{{margin-top:48px}}.finding{{margin:12px 0}}.finding.critical{{border-left:5px solid var(--red)}}.finding.high{{border-left:5px solid var(--amber)}}.action{{font-weight:650}}
blockquote,pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#17211b;color:#eff7f1;border-radius:14px;padding:20px}}blockquote{{font-size:19px;margin:12px 0}}code{{font-family:ui-monospace,SFMono-Regular,monospace}}
.columns{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}@media(max-width:720px){{.columns{{grid-template-columns:1fr}}}}
footer{{margin-top:52px;color:var(--muted);font-size:13px}}
</style></head><body><main>
<header><div class="eyebrow">Sarvam FieldKit · incident evidence</div><h1>{html.escape(incident.incident_id)}</h1>
<p class="summary">{html.escape(incident.use_case)} for {html.escape(incident.customer)}</p>
<span class="pill">{html.escape(diagnosis.primary_classification)}</span></header>
<section><h2>Request snapshot</h2><div class="grid">
<div class="metric"><span>model / mode</span><strong>{html.escape(incident.model)} · {html.escape(incident.mode)}</strong></div>
<div class="metric"><span>language</span><strong>{html.escape(incident.language_code)}</strong></div>
<div class="metric"><span>HTTP / retryable</span><strong>{incident.http_status} · {str(diagnosis.retryable).lower()}</strong></div>
<div class="metric"><span>request ID</span><strong>{html.escape(incident.request_id or "not captured")}</strong></div></div></section>
<section><h2>Measured evidence</h2><div class="grid">{metric_items}</div></section>
<section><h2>What matters</h2>{finding_cards}</section>
<section><h2>Expected vs observed</h2><div class="columns"><div><h3>Expected</h3><blockquote>{html.escape(incident.expected_transcript or "Not supplied")}</blockquote></div><div><h3>Observed</h3><blockquote>{html.escape(incident.observed_transcript or "No transcript returned")}</blockquote></div></div></section>
<section><h2>Customer update</h2><div class="panel">{html.escape(diagnosis.customer_update)}</div></section>
<section><h2>Minimal reproduction</h2><pre><code>{html.escape(diagnosis.reproduction_curl)}</code></pre></section>
<footer>Generated locally. Review transcript and incident fields for sensitive content before sharing. One incident is not a benchmark.</footer>
</main></body></html>"""


def write_reports(diagnosis: Diagnosis, output_dir: str | Path) -> dict[str, Path]:
    diagnosis.incident.validate()
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stem = diagnosis.incident.incident_id
    markdown = markdown_report(diagnosis)
    paths = {
        "markdown": directory / f"{stem}.md",
        "json": directory / f"{stem}.json",
        "html": directory / f"{stem}.html",
    }
    paths["markdown"].write_text(markdown, encoding="utf-8")
    paths["json"].write_text(
        json.dumps(diagnosis.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paths["html"].write_text(html_report(diagnosis, markdown), encoding="utf-8")
    return paths
