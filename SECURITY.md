# Security and customer-data policy

FieldKit is intended for customer incident diagnosis, where audio and transcripts may contain
personal or commercially sensitive information.

- Never commit `SARVAM_API_KEY`, customer audio, raw credentials, or unredacted production traces.
- Obtain customer permission before retaining or sharing an audio sample.
- Keep audio in an ignored `customer-audio/` directory or an approved secure system.
- Replace names, phone numbers, addresses, account identifiers, and request content unless essential
  to the failure and explicitly permitted.
- Curl templates use audio basenames and the `$SARVAM_API_KEY` placeholder. The client does not copy audio or read credential values into reports.
- Accepted free-form fields are exported without automatic redaction. A credential pasted into a transcript, note, or error message can therefore appear in a report.
- Review generated reports manually before sharing; free-form fields can still contain sensitive information.
- Delete local customer material according to the agreed retention policy.

To report a security problem, contact the repository owner privately rather than opening a public
issue containing customer material.
