# FieldKit incident report — kn-codemix-order-001

## Executive summary

**Classification:** `customer-impact/critical_term_loss`<br>
**Retryable unchanged:** `false`<br>
**Customer:** NammaCart Support<br>
**Use case:** Kannada-English ecommerce support-call transcription

## Request snapshot

| Field | Value |
|---|---|
| Endpoint | `/speech-to-text` |
| Model | `saaras:v3` |
| Mode | `codemix` |
| Requested language | `kn-IN` |
| Detected language | `kn-IN` |
| Audio duration | `8.4000 seconds` |
| HTTP status | `200` |
| Error code | `n/a` |
| Request ID | `demo-request-redacted` |
| Latency | `842.0000 ms` |

## Transcript evidence

**Expected**

> ನನ್ನ order ಇನ್ನೂ deliver ಆಗಿಲ್ಲ, order number 4821.

**Observed**

> ನನ್ನ order ಇನ್ನೂ ಆಗಿಲ್ಲ, number 421.

## Metrics

| Metric | Value |
|---|---|
| `word_error_rate` | 0.2500 |
| `character_error_rate` | 0.3514 |
| `critical_term_recall` | 0.3333 |
| `missing_critical_terms` | deliver, 4821 |
| `numeral_recall` | 0.0000 |
| `missing_numerals` | 4821 |
| `expected_script_distribution` | {"Kannada": 0.303, "Latin": 0.697} |
| `observed_script_distribution` | {"Kannada": 0.4762, "Latin": 0.5238} |

## Findings

| Severity | Code | Finding | Next action |
|---|---|---|---|
| critical | `critical_term_loss` | Commercially important terms were lost. | Do not judge only by aggregate WER; reproduce and escalate the term-level deletion with customer impact. |
| critical | `numeral_loss` | Spoken numeric values were not preserved. | Test verbatim and transcribe modes; treat phone, amount, OTP, and identifier errors as high-risk. |

## Minimal reproduction

```bash
curl -X POST https://api.sarvam.ai/speech-to-text \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -F file=@customer-order-call.wav \
  --form-string model=saaras:v3 \
  --form-string mode=codemix \
  --form-string language_code=kn-IN
```

## Customer update

We reviewed the supplied Kannada-English ecommerce support-call transcription incident and classified it as customer-impact/critical_term_loss. The most important finding is: Commercially important terms were lost. Missing critical terms: deliver, 4821. Request ID: demo-request-redacted. Next action: Do not judge only by aggregate WER; reproduce and escalate the term-level deletion with customer impact. This is evidence from one incident, so we are not generalising it to overall model quality.

## Research / engineering escalation

```text
Incident: kn-codemix-order-001
Customer/use case: NammaCart Support — Kannada-English ecommerce support-call transcription
Request: POST /speech-to-text; model=saaras:v3; mode=codemix; language_code=kn-IN; audio_seconds=8.4
Request ID / latency: demo-request-redacted / 842.0 ms
Expected: ನನ್ನ order ಇನ್ನೂ deliver ಆಗಿಲ್ಲ, order number 4821.
Observed: ನನ್ನ order ಇನ್ನೂ ಆಗಿಲ್ಲ, number 421.
WER/CER: 0.25 / 0.35135135135135137
Findings:
- [critical] critical_term_loss: Missing critical terms: deliver, 4821.
- [critical] numeral_loss: Missing numerals: 4821.
Reproduction: use the attached curl template and original permitted audio. Please confirm whether the behavior reproduces and return a tracking reference or recommended workaround.
```

## Evidence limits

- One incident cannot establish aggregate model quality or language-wide performance.
- WER and CER do not fully capture semantic correctness or customer impact.
- Reference transcripts must be independently reviewed; noisy labels create misleading metrics.
- Pricing and rate-limit values are a dated documentation snapshot; verify the dashboard before commitments.

## Commercial references

- [Sarvam pricing](https://docs.sarvam.ai/api-reference-docs/pricing)
- [Sarvam credits and rate limits](https://docs.sarvam.ai/api/ratelimits)
