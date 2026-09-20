# Sarvam FieldKit

Diagnose a multilingual speech-transcription failure and produce a customer update, an engineering report, and a reproduction command from the same incident.

[![CI](https://github.com/Hritikd/sarvam-fieldkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Hritikd/sarvam-fieldkit/actions/workflows/ci.yml)

![FieldKit incident report preview showing a Kannada-English transcription failure](docs/fieldkit-preview.svg)

A customer reports that a transcription dropped an order number. Engineering needs the request, expected and observed output, and a way to reproduce it. The customer needs to know what failed and what to try next.

FieldKit produces both from one incident file. It works offline for demos and can call
[Sarvam Saaras v3](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe) when an API key is available.

> Independent portfolio project. Not an official Sarvam AI product.

## Try it in a minute

```bash
git clone https://github.com/Hritikd/sarvam-fieldkit
cd sarvam-fieldkit
uv sync
uv run fieldkit demo
```

The command diagnoses a synthetic Kannada-English ecommerce call and writes three portable reports:

```text
classification : customer-impact/critical_term_loss
retryable      : false
WER / CER      : 0.25 / 0.35135135135135137
findings       :
  - critical critical_term_loss: Commercially important terms were lost.
  - critical numeral_loss: Spoken numeric values were not preserved.
```

Open the standalone report:

```bash
open reports/kn-codemix-order-001.html   # macOS
```

No API key, customer audio, or network call is required for the demo.

## Why WER is not enough

The example’s Word Error Rate is `0.25`. That number alone does not communicate that the missing
items are the action word **deliver** and order identifier **4821**. FieldKit therefore layers
business-sensitive checks on top of WER and CER:

| Check | Question it answers |
|---|---|
| Critical-term recall | Did the model preserve the entities and actions that drive the workflow? |
| Numeral preservation | Are phone numbers, amounts, OTPs, dates, and identifiers still trustworthy? |
| Script distribution | Did a code-mixed output preserve both the Indic and Latin scripts? |
| Language agreement | Does detected language agree with an explicitly requested BCP-47 code? |
| Request diagnosis | Is this actually a model problem—or auth, validation, quota, rate limit, or service load? |

The tool does **not** claim that one sample measures overall model quality.

## The diagnostic loop

```mermaid
flowchart LR
    A["Customer incident"] --> B["Selected request fields"]
    B --> C["Integration + API diagnosis"]
    C --> D["Transcript and business metrics"]
    D --> E["Minimal reproduction"]
    E --> F["Research escalation"]
    E --> G["Customer update + workaround"]
    F --> H["Tracking reference / model feedback"]
    G --> H
```

FieldKit separates failures before escalating:

| Signal | Classification | Retry unchanged? | Correct next move |
|---|---|---:|---|
| `403` + `invalid_api_key_error` | Authentication | No | Fix `api-subscription-key` |
| `400`, `413`, `422` | Request validation | No | Fix endpoint, fields, format, or duration |
| `429` + `insufficient_quota_error` | Credits exhausted | No | Add credits or upgrade |
| `429/503` + `rate_limit_exceeded_error` | Capacity | Yes | Back off with jitter; inspect rate/burst limits |
| `500/503` | Transient service | Yes | Bounded exponential backoff; preserve request ID |
| `200` + harmful transcript gap | Model/customer impact | No automatic retry | Reproduce, expand sample set, escalate precisely |

## Diagnose your own incident

Copy [`examples/kannada-codemix-incident.json`](examples/kannada-codemix-incident.json), then run:

```bash
uv run fieldkit diagnose path/to/incident.json --output reports
```

The incident schema rejects unknown fields and restricts report identifiers to safe filenames.
It does not redact the contents of accepted fields: transcripts, notes, and error messages can
still contain sensitive data. Review every report before sharing. Keep customer audio outside
the repository. Offline diagnosis analyzes supplied evidence; it does not replay the API request.

## Call Saaras v3 live

Live calls require a Sarvam API key and may incur charges. Keep the key in the environment:

```bash
export SARVAM_API_KEY="..."

uv run fieldkit live sample.wav \
  --mode codemix \
  --language-code kn-IN \
  --reference "ನನ್ನ order ಇನ್ನೂ deliver ಆಗಿಲ್ಲ, order number 4821." \
  --critical-term deliver \
  --critical-term 4821 \
  --incident-id kn-live-001
```

The live path:

- sends multipart audio to `POST /speech-to-text` with `model=saaras:v3`;
- refuses WAV files longer than the 30-second synchronous REST limit;
- retries only `429`, `500`, and `503` failures, with bounded exponential backoff;
- captures request ID, detected language, language probability, and observed latency;
- never writes the API key or copies audio into the report directory.

For recordings longer than 30 seconds, use Sarvam’s Batch API rather than this v1 REST client.

## Model the commercial side

```bash
uv run fieldkit cost --requests 10000 --seconds 18.2 --peak-rpm 75
```

```text
billed seconds/request   : 19
total audio hours        : 52.7778
estimated STT cost       : ₹1,583.33
minimum plan by peak RPM : Pro
```

The estimate uses the documentation snapshot dated **2026-07-16**: STT at ₹30/hour, billed per
second with every request rounded up, and REST limits of 60/100/4,000 requests per minute for
Starter/Pro/Business. It excludes taxes, retries, negotiated pricing, and account-specific limits.
Always verify the [pricing page](https://docs.sarvam.ai/api-reference-docs/pricing) and the customer’s
dashboard before making a commitment.

## What the report contains

- Selected endpoint, model, mode, language, duration, status, and request-ID fields
- Expected and observed transcripts
- WER, CER, critical-term recall, numeral recall, and script distribution
- Findings with evidence and next actions
- A copy-pasteable curl reproduction using `$SARVAM_API_KEY`
- A draft customer status update to review before sharing
- A research/engineering escalation
- Explicit limitations to prevent overclaiming
- Markdown, JSON, and dependency-free standalone HTML outputs

## Develop and test

```bash
uv sync
uv run python -m unittest discover -s tests -v
uv run python -m compileall -q src tests
```

The test suite covers Unicode metrics, customer-impact classification, auth/quota/rate-limit
separation, per-request billing rounding, plan thresholds, multipart encoding, retry behavior,
schema rejection, report path traversal, shell quoting, and report generation. No test calls a live API.

## Read the source in this order

| Order | File | What it teaches |
|---:|---|---|
| 1 | [`BRIEF.md`](BRIEF.md) | User, problem, scope, and what v1 refuses to become |
| 2 | [`diagnostics.py`](src/fieldkit/diagnostics.py) | The customer-to-research classification logic |
| 3 | [`metrics.py`](src/fieldkit/metrics.py) | Unicode-aware WER, CER, entities, numerals, and scripts |
| 4 | [`sarvam.py`](src/fieldkit/sarvam.py) | Multipart auth, safe retries, latency, and REST limits |
| 5 | [`commercial.py`](src/fieldkit/commercial.py) | Cost and rate-limit plan reasoning |
| 6 | [`report.py`](src/fieldkit/report.py) | Translating one diagnosis for two audiences |
| 7 | [`INTERVIEW_PREP.md`](docs/INTERVIEW_PREP.md) | Technical GTM explanation and practice drills |

## Limitations

- It diagnoses individual labelled incidents; it is not a multilingual benchmark suite.
- WER/CER miss semantic and acoustic nuance, so human review remains necessary.
- Only the synchronous Saaras REST path is implemented; Batch and WebSocket are out of v1 scope.
- Cost and rate-limit values can change and must be checked before customer commitments.
- The included Kannada-English incident is synthetic and has no real customer or production audio.
- Competitive-provider comparison is intentionally excluded; the project is about operating a
  customer feedback loop, not publishing a leaderboard from an inadequate dataset.

## Next experiment

Use a consented set of labelled utterances to check whether critical-term and numeral alerts agree
with a human reviewer. Track false alarms and missed harmful errors by language before expanding
the diagnostic rules. The included synthetic incident proves the workflow, not general accuracy.

## License

[MIT](LICENSE) © Hritik Datta
