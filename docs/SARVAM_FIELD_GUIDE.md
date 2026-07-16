# Sarvam Model API field guide

Current documentation snapshot: **2026-07-16**. Verify live documentation and the customer’s
dashboard before making technical, capacity, or commercial commitments.

## 1. Product map

| Customer need | Current product/model | Operational question |
|---|---|---|
| Short speech transcription | Saaras v3 REST | Is audio ≤30 seconds and immediate output required? |
| Long recording / diarization | Saaras Batch | Is the file ≤2 hours, and does the workflow tolerate async polling? |
| Live captions / voice agents | Saaras WebSocket | What are acceptable partial-result latency and connection burst patterns? |
| Text to speech | Bulbul v3 | Which voice/language, and is input ≤2,500 characters for REST? |
| Indic translation | Mayura / Sarvam Translate | Which language set, transliteration, and glossary behavior matter? |
| Chat/reasoning | Sarvam-30B / Sarvam-105B | What quality, latency, context, and cost trade-off does the use case need? |
| Document understanding | Sarvam Vision / Document Intelligence | How many pages, what scripts/layouts, and what structured output is required? |

Sources: [model overview](https://docs.sarvam.ai/api/getting-started/models),
[Saaras](https://docs.sarvam.ai/api-reference-docs/getting-started/models/saaras),
[Bulbul](https://docs.sarvam.ai/api-reference-docs/text-to-speech/api/overview), and
[chat](https://docs.sarvam.ai/api/api-guides-tutorials/chat-completion/overview).

## 2. Saaras v3 output modes are product choices

The same audio can produce deliberately different outputs. Choosing the wrong mode is an
integration/product error, not necessarily a model-quality error.

| Mode | Intended output | Use it when |
|---|---|---|
| `transcribe` | Original language with formatting and number normalization | Search, subtitles, readable call transcripts |
| `translate` | English translation | An English-speaking operator needs the meaning |
| `verbatim` | Word-for-word, including fillers and spoken numbers | Compliance, QA, or forensic review needs fidelity |
| `translit` | Roman/Latin script | The user understands the language but cannot read its native script |
| `codemix` | English words in Latin; Indic words in native script | Chats and speech naturally mix English and an Indian language |

Interview example: a customer says spoken digits are “wrong” because `transcribe` normalized them.
Before filing a model bug, reproduce with `verbatim` and ask whether the workflow needs semantic
readability or word-for-word preservation.

Source: [Saaras REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe).

## 3. Endpoint choice

### REST

- Synchronous, immediate response
- Maximum 30-second audio
- Broad common audio format support
- Best for quick tests, short messages, and interactive non-streaming flows

### Batch

- Asynchronous jobs
- Up to two hours per file
- Appropriate for call recordings and bulk media
- Diarization is a separately priced capability
- Poll safely; the SDK uses conservative defaults

### WebSocket

- Real-time audio and partial results
- Appropriate for voice agents and live captions
- Connection *opening bursts* matter, not only concurrent connections
- A rejected rate-limited connection is closed rather than queued

The correct GTM answer starts with workflow constraints: duration, latency, concurrency, audio
format, diarization, and tolerance for asynchronous processing.

## 4. Authentication and error taxonomy

Sarvam uses `api-subscription-key`. A missing or invalid key returns **403**, not 401. Read both
HTTP status and `error.code`.

| Status/code | Meaning | Retry? | Customer action |
|---|---|---:|---|
| 400 | Bad body or parameter | No | Correct the request |
| 403 + `invalid_api_key_error` | Bad/missing key | No | Fix credential/configuration |
| 413 | Payload too large | No | Change endpoint or payload |
| 422 | Schema/business validation | No | Correct fields or use-case limit |
| 429 + `insufficient_quota_error` | Credits exhausted | No | Add credits/upgrade |
| 429/503 + `rate_limit_exceeded_error` | Capacity/burst | Yes | Back off, add jitter, review limits |
| 500/503 | Transient server issue | Yes | Bounded retry; escalate if persistent |

Never blindly retry 400, 403, or 422. It adds latency, load, and confusion without changing the
invalid condition.

Source: [errors and troubleshooting](https://docs.sarvam.ai/api/errors-troubleshooting).

## 5. Current speech commercial model

| Item | Published value |
|---|---:|
| Speech to Text | ₹30/hour |
| Speech to Text with diarization | ₹45/hour |
| Speech to Text + Translate | ₹30/hour |
| Billing unit | Per audio second; each request rounded up |

Rounding creates an architectural trade-off. Ten one-second requests are billed as ten seconds;
one ten-second request is also ten seconds, but excessive micro-chunking can increase rounding
overhead and request-rate pressure when durations are fractional.

Published real-time REST STT request limits:

| Plan | Requests/minute |
|---|---:|
| Starter | 60 |
| Pro | 100 |
| Business | 4,000 |

Limits are enforced per account; keys share the pool. Credits and limits are separate: topping up
credits does not automatically raise the rate limit.

Sources: [pricing](https://docs.sarvam.ai/api-reference-docs/pricing) and
[credits/rate limits](https://docs.sarvam.ai/api/ratelimits).

## 6. Discovery questions before a demo or solution

1. What user action begins the workflow?
2. Which languages, scripts, accents, and code-mix patterns occur in production?
3. Is the audio telephony 8 kHz, mobile 16 kHz, compressed, noisy, or multi-speaker?
4. Is the output for a human, search index, agent, compliance archive, or business transaction?
5. Which errors are merely inconvenient, and which create financial/regulatory harm?
6. Do you need original script, English meaning, transliteration, verbatim speech, or code-mix?
7. What are p50/p95 duration, daily volume, and peak requests per minute?
8. What latency is acceptable at p50 and p95?
9. Do you need synchronous, batch, or streaming behavior?
10. What is the current baseline and the labelled acceptance set?
11. What customer data may be retained or shared with support/research?
12. Who owns rollout, monitoring, fallback, and incident communication?

## 7. A reproducible model-feedback packet

Research needs:

- Timestamp, endpoint, model, mode, language parameter, SDK/client version
- Sanitized request shape, audio characteristics, and permitted original sample
- Request ID, HTTP status, error code, observed latency
- Human-reviewed reference and raw observed output
- Exact failure span and taxonomy: deletion, insertion, substitution, script drift, language error
- Business impact: what downstream action failed?
- Whether it reproduces, how often, and on what nearby samples
- Minimal reproduction and any workaround already tested

“Kannada transcription is bad” is not actionable. “In 7/20 consented 8 kHz Kannada-English
support samples, `mode=codemix` deleted English delivery verbs; request IDs attached; explicit
`kn-IN` and `unknown` behave the same; order-number recall is unaffected” is actionable.

## 8. Changelog awareness

As of June 2026, `/speech-to-text` defaults to `saaras:v3`; the old dedicated translation endpoint
is legacy for new work. Sarvam-M is deprecated in favor of Sarvam-30B and Sarvam-105B.

The January 2026 changelog says `input_audio_codec` was removed/ignored because supported codecs are
auto-detected, while some current reference prose still describes explicit PCM codec behavior.
In a customer engagement, do not guess: check the current OpenAPI/SDK behavior, reproduce with the
actual payload, and flag documentation ambiguity precisely.

Source: [Sarvam changelog](https://docs.sarvam.ai/api-reference-docs/changelog).
