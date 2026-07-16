# Sarvam technical GTM interview preparation

This guide is designed for a potentially immediate interview for **GTM & Strategy, Model API**.
It prioritizes demonstrated reasoning over memorized slogans.

## 1. Understand what the role actually is

The role combines four jobs:

1. **Customer owner:** move an account from API key to production and keep the loop closed.
2. **Solutions engineer:** read documentation, reproduce failures, write unblocker scripts, and
   choose the right endpoint/model/mode.
3. **Voice of customer:** turn complaints into evidence that research and engineering can act on.
4. **Market/product sensor:** notice repeated use cases, objections, gaps, and competitive patterns,
   then develop a point of view rather than forwarding anecdotes.

Your interview should repeatedly demonstrate this loop:

> Understand the workflow → reproduce the issue → separate integration from model behavior →
> quantify customer impact → recommend a safe next action → relay precise evidence → close the loop.

Official role: [GTM & Strategy, Model API](https://www.sarvam.ai/careers/jobs/0fe3d2d1-5d44-4039-b3f5-38a8348f1ebd).

## 2. Your 90-second introduction

Use this structure, then rewrite it in your own speaking voice:

> I work at the intersection of product judgment and AI engineering. At Pre6, I have had exposure
> to [insert the actual customer/product responsibility you can defend]. Outside work, I build the
> systems behind reliable AI products: agent evaluations, LLM safety, model internals, and small
> developer tools. What attracts me to Sarvam’s Model API GTM role is that it requires both sides:
> helping a customer get from an API key to a working product, and converting what happens in the
> field into precise feedback for product, research, and engineering. To prepare, I built Sarvam
> FieldKit. It takes a failing multilingual speech interaction, distinguishes integration, quota,
> capacity, service, and model-quality failures, measures the transcript gap, and produces both a
> customer update and a research-ready reproduction. I want a role where technical curiosity is
> useful only when it creates customer and product impact, and that is why this role fits me.

Do not claim Pre6 outcomes you cannot substantiate. Replace the bracketed sentence with one true,
specific example containing your action and measurable result.

## 3. Five-minute FieldKit demo

### Minute 0–1: start from the customer

Say:

> A Kannada-English ecommerce support team reports that an order call is transcribed incorrectly.
> The easy response is to forward the complaint. The useful response is to create reproducible
> evidence, identify whether the problem is integration or model behavior, and protect the customer
> while research investigates.

Run:

```bash
uv run fieldkit demo
```

### Minute 1–2: show why one metric is insufficient

Point out:

- WER is 0.25—not catastrophic by itself.
- The missing word is `deliver`, which changes the business action.
- Order number `4821` became `421`, which can route the workflow to the wrong transaction.
- Critical-term and numeral recall therefore carry more customer meaning than aggregate WER.

### Minute 2–3: show operational diagnosis

Open the HTML report and explain the failure partition:

- 403 invalid key → configuration, no retry
- 400/413/422 → request correction, no retry
- 429 quota → commercial resolution, no retry
- 429/503 capacity → bounded retry and limit review
- 500/503 → transient retry plus request-ID preservation
- 200 with transcript gap → reproduce and escalate as model/customer-impact evidence

### Minute 3–4: show the two-audience translation

The customer gets:

- acknowledgement;
- what was reproduced;
- immediate next action/workaround;
- no premature promise that the model is fixed.

Research gets:

- model, mode, language, duration, request ID, latency;
- expected/observed transcript;
- exact missing entities;
- a minimal curl reproduction;
- explicit limits of the evidence.

### Minute 4–5: show commercial judgment

```bash
uv run fieldkit cost --requests 10000 --seconds 18.2 --peak-rpm 75
```

Explain that published usage pricing suggests about ₹1,583.33 for that synthetic volume, while a
75 RPM peak exceeds the Starter’s published 60 RPM and fits within Pro’s 100 RPM. Then add:

> This is directional. I would verify the account dashboard, retries, traffic distribution, taxes,
> and any negotiated terms before making a commitment.

Finish with:

> V1 is intentionally an incident tool, not a benchmark. My next step would be a consented,
> versioned evaluation set across languages, devices, noise conditions, and high-impact entities.

## 4. Technical questions you must be able to answer

### “How would you debug a bad transcription?”

1. Capture consent, timestamp, request ID, endpoint, model/version, mode, language, SDK version.
2. Preserve the raw response; do not rewrite it into a cleaner anecdote.
3. Confirm audio duration, format, sample rate/channel properties, noise, speaker count.
4. Establish a human-reviewed reference transcript.
5. Reproduce with the smallest permitted sample.
6. Check whether the chosen mode matches the downstream job.
7. Compare explicit language code with `unknown` auto-detection when relevant.
8. Separate integration/status failures from a successful but poor output.
9. Measure WER/CER, but also entities, numerals, negations, and domain-critical terms.
10. Add adjacent representative samples before claiming a pattern.
11. Give the customer a workaround/fallback and a next-update time.
12. Send research a precise packet and close the customer loop when resolved.

### “When would you use REST, Batch, or WebSocket STT?”

- REST: short ≤30-second requests that need an immediate complete response.
- Batch: long files, asynchronous throughput, or diarization; up to two hours/file.
- WebSocket: live partial results for agents, captions, or streaming interfaces.

Then ask about latency, duration distribution, concurrency, burst behavior, diarization, and failure
recovery. Endpoint selection is a product decision, not just a code choice.

### “What is the difference between 429 errors?”

- `insufficient_quota_error`: money/credits are exhausted. Waiting does not fix it.
- `rate_limit_exceeded_error`: request capacity/burst exceeded. Backoff and plan/traffic changes can.

This distinction prevents a support agent from telling a customer to retry indefinitely when the
account needs credits.

### “Why is blindly retrying dangerous?”

- It cannot repair bad credentials or invalid payloads.
- It adds latency and cost.
- It can amplify a service incident or retry storm.
- It hides the original error and confuses customer communication.
- Non-idempotent operations can duplicate effects.

Retry only transient classes, cap attempts, add jitter, preserve observability, and define fallback.

### “How would you evaluate code-mixed ASR?”

- Recruit native reviewers and define transcription conventions first.
- Stratify by language pair, script, accent/region, device, sample rate, noise, and domain.
- Measure WER/CER plus language/script consistency, entity/numeral recall, and semantic/task success.
- Separate deletions, insertions, substitutions, transliteration errors, and language-ID errors.
- Track both average and worst/high-impact slices.
- Version the dataset and model; prevent tuning against the test set.
- Pair offline evaluation with monitored production feedback.

### “How would you protect customer data?”

- Obtain permission before retaining or sharing audio.
- Minimize collection and redact PII from derived artifacts.
- Keep API keys in a secret manager/environment, never reports or repositories.
- Define retention, access, deletion, and incident policies.
- Use synthetic fixtures for public demos.
- Send research only the minimum permitted evidence and preserve provenance.

## 5. Product and commercial questions

### “A customer wants a voice agent. What do you ask?”

Ask in this order:

1. Who calls whom, and what job must the conversation complete?
2. Which languages, scripts, accents, and code-mix patterns occur?
3. What errors are tolerable versus financially, medically, or legally dangerous?
4. What are p50/p95 call length, concurrency, and peak new connections?
5. What latency feels conversational at p50/p95?
6. Is barge-in, interruption, or streaming partial text required?
7. What telephony codec/sample rate and noise conditions exist?
8. What systems/actions will the agent access?
9. What fallback exists when confidence is low or an API is unavailable?
10. What labelled acceptance set and rollout gate will define success?

Only then map models and APIs.

### “How do you price or size the opportunity?”

For STT:

```text
monthly audio hours = requests × billed seconds per request ÷ 3,600
usage cost = monthly audio hours × ₹30/hour
```

Then model:

- peak RPM/connections and required plan;
- retry rate and failed-call cost;
- seasonality and burstiness;
- other APIs in the pipeline (LLM, translation, TTS, vision);
- integration/support effort;
- value created or cost avoided by the customer;
- expansion path from POC to production.

Do not confuse API cost with price or customer value. A strong GTM answer links technical usage to
business outcomes and risk.

### “How would you prioritize model feedback?”

Use a simple score:

```text
priority = affected volume × customer severity × reproducibility × strategic relevance
```

Then adjust for safety/regulatory risk, revenue/retention, workaround availability, and research
effort. One dramatic anecdote should not automatically outrank a repeatable issue affecting many
accounts—but a rare safety-critical failure may deserve immediate escalation.

## 6. Case drills

### Case A: “Accuracy is bad in Kannada.”

Bad answer: “I’ll tell the model team.”

Strong response:

1. Ask for specific workflow, samples, consent, expected outputs, and impact.
2. Check endpoint/model/mode/language and audio conditions.
3. Reproduce and build a reviewed Kannada slice.
4. Segment by native/code-mixed speech, accent, noise, device, and entities.
5. Quantify the pattern and compare to the customer’s current baseline.
6. Give an immediate mode/audio/fallback workaround if one is supported by evidence.
7. Escalate with request IDs and close the loop on a defined cadence.

### Case B: A POC works; production gets 429s.

Investigate whether the code is quota or rate-limit related. Calculate actual peak RPM, not daily
average. Check whether multiple API keys share one account pool, whether clients open connections in
bursts, and whether retries amplify the peak. Add bounded backoff/jitter, queue or shape traffic,
and align the account plan with the real production profile.

### Case C: The customer asks for a guaranteed accuracy percentage.

Do not invent one. Accuracy depends on language, domain, audio, labels, and metric. Offer to create a
representative acceptance set, agree on business-weighted metrics, run the current model/version,
and define a rollout threshold. State what published evidence exists without converting it into a
guarantee for their distribution.

### Case D: Product wants a feature because one large customer requested it.

Clarify revenue/retention impact and workaround, then look for the underlying reusable job across
accounts. Estimate how many customers share it, strategic fit, research/engineering cost, and
whether a services solution is more appropriate. Bring the original evidence and a point of view.

## 7. Map your existing work to the role

Use these proof points selectively:

| Role signal | Your evidence | Interview framing |
|---|---|---|
| Model understanding | `loom`, `nabla`, `mosaic` | You understand what models do internally, but can explain it plainly |
| Evals/reliability | `agent-evals-lab`, `verdict` | You measure behavior instead of relying on demos alone |
| API correctness | `introspect-mcp`, `contract-watch` | You care about exact interfaces, version drift, and reproducibility |
| Customer/product ownership | `website-in-a-whatsapp` | You designed a user promise, orchestration, payment, QA, and honest launch boundary |
| Technical GTM bridge | `sarvam-fieldkit` | You translate one customer failure into action for customer and research |

Do not list repositories mechanically. For every example, explain: problem → your decision → tradeoff
→ evidence → what you learned → how it applies to Sarvam customers.

## 8. Behavioral stories to prepare

Write one STAR story for each:

1. You debugged something ambiguous without hand-holding.
2. You changed a product based on user/customer evidence.
3. You disagreed with engineering, product, or a stakeholder and resolved it constructively.
4. You handled multiple urgent threads without dropping communication.
5. You made a mistake, surfaced it early, and repaired trust.
6. You taught a technical concept to a non-technical person.
7. You shipped under time pressure while cutting scope deliberately.
8. You found a recurring pattern and proposed a product/process improvement.

Each story needs numbers or observable results, but never fabricate them.

## 9. Questions to ask Sarvam

Pick four based on interviewer seniority:

- What separates someone who is merely responsive in this role from someone exceptional after six months?
- Where do Model API customers most often stall between first successful call and production?
- How is field feedback currently structured and prioritised with research and engineering?
- Which model errors are technically understood but still difficult to translate into customer expectations?
- How do GTM, product, and research divide ownership during a production incident?
- Which usage patterns or verticals are expanding faster than expected?
- What does a successful POC-to-production conversion look like, and which metrics matter internally?
- How much room does this role have to build reusable tooling, cookbooks, and reference applications?
- What would you want the person joining to diagnose or improve in their first 30 days?

Avoid asking questions answered on the homepage. Use questions to show operational curiosity.

## 10. Immediate preparation sequence

If the interview can arrive within hours:

### First 45 minutes

- Run the FieldKit demo twice.
- Read [`SARVAM_FIELD_GUIDE.md`](SARVAM_FIELD_GUIDE.md).
- Explain all five Saaras modes aloud without notes.
- Explain 403, the two 429 cases, and 500/503.

### Next 45 minutes

- Practice the five-minute demo with a timer.
- Recalculate the sample cost by hand.
- Explain why the 75 RPM example implies Pro by published limits.
- State every assumption before the interviewer has to challenge it.

### Next 60 minutes

- Write eight STAR story bullet sheets.
- Replace the bracket in the 90-second introduction with one defensible Pre6 achievement.
- Record yourself answering “Why Sarvam?”, “Why GTM?”, and “Why you?”

### Next 45 minutes

- Drill Cases A–D above without notes.
- Practice turning a vague complaint into five precise questions.
- Practice telling a customer “I do not know yet” while still owning the next step.

### Final 30 minutes

- Check audio, camera, résumé, job description, GitHub links, and demo command.
- Keep one terminal at the repository root and one browser on the generated report.
- Prepare four questions for the interviewer.
- Stop adding features. Calm delivery is part of customer-facing competence.
