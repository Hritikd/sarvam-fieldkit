# Security and customer-data policy

FieldKit is intended for customer incident diagnosis, where audio and transcripts may contain
personal or commercially sensitive information.

- Never commit `SARVAM_API_KEY`, customer audio, raw credentials, or unredacted production traces.
- Obtain customer permission before retaining or sharing an audio sample.
- Keep audio in an ignored `customer-audio/` directory or an approved secure system.
- Replace names, phone numbers, addresses, account identifiers, and request content unless essential
  to the failure and explicitly permitted.
- Reports include file basenames and `$SARVAM_API_KEY`, never credential values or copied audio.
- Review generated reports manually before sharing; free-form transcript fields can still contain PII.
- Delete local customer material according to the agreed retention policy.

To report a security problem, contact the repository owner privately rather than opening a public
issue containing customer material.
