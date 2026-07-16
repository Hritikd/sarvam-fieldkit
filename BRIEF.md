# PRODUCT BRIEF — Sarvam FieldKit

## What is this?

Sarvam FieldKit turns one failing Saaras speech-to-text interaction into a reproducible incident packet: a sanitized request, measurable transcript-quality gaps, likely integration causes, retry guidance, a research-ready bug report, and a clear customer update.

## Who is it for?

Hritik, acting as the technical GTM owner for an Indian startup whose Kannada-English support-call transcription is dropping commercially important English terms. A customer has sent him an audio sample, the expected sentence, and an API response; he must unblock the integration and give Sarvam's research team evidence they can reproduce.

## The problem

Today this investigation is scattered across Postman or curl, an ad hoc Python script, screenshots, Slack messages, and a spreadsheet. That makes it easy to confuse a bad model output with a wrong Saaras mode, legacy model, invalid language assumption, unsupported file, exhausted quota, rate limit, or transient service failure. Customer context gets lost, research receives vague feedback, and nobody has a single artifact that closes the loop.

## The solution

The user records or imports one incident, optionally replays it against Sarvam, and gets a portable report containing request metadata, Word and Character Error Rates, critical-term recall, code-mix/script analysis, a failure taxonomy, retryability, estimated API cost, a minimal curl reproduction, an engineering escalation, and a customer-safe response. A fixture mode works without an API key so the diagnostic workflow is always demonstrable.

## V1 does

- Diagnose one Saaras v3 REST speech-to-text incident from JSON.
- Replay audio against the live `/speech-to-text` endpoint when `SARVAM_API_KEY` is available.
- Measure WER, CER, critical-term recall, numeral preservation, and script distribution.
- Separate integration, quota, transient-service, and model-quality failures.
- Export Markdown, JSON, and standalone HTML incident reports.
- Estimate speech API cost and plan fit from usage and peak request rate.

## V1 does not

- Stream microphone audio or implement the WebSocket API.
- Replace a statistically meaningful multilingual evaluation dataset.
- Compare Sarvam against competing providers.
- Store customer audio, API keys, or incidents in a hosted database.
- Claim that one sample establishes general model quality.

## Pressure-test answers

- **One sentence:** Paste a failing multilingual speech request and get the evidence needed to unblock the customer and brief research.
- **Real user:** Hritik handling a Kannada-English transcription escalation during a technical GTM engagement.
- **Current workaround:** curl/Postman, one-off scripts, screenshots, Slack, and spreadsheets.
- **Reason to switch:** FieldKit creates one sanitized, measurable, reproducible artifact for both sides of the customer/research loop.
- **First action:** Run `fieldkit diagnose examples/kannada-codemix-incident.json`.
