from __future__ import annotations

import json
import mimetypes
import os
import random
import time
import urllib.error
import urllib.request
import uuid
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


API_URL = "https://api.sarvam.ai/speech-to-text"
RETRYABLE_STATUSES = {429, 500, 503}


class SarvamAPIError(RuntimeError):
    def __init__(
        self,
        status: int,
        code: str | None,
        message: str,
        body: dict[str, Any] | None = None,
    ):
        super().__init__(f"Sarvam API error {status} ({code or 'unknown'}): {message}")
        self.status = status
        self.code = code
        self.message = message
        self.body = body or {}


@dataclass(slots=True)
class LiveTranscription:
    payload: dict[str, Any]
    latency_ms: float


def wav_duration(path: str | Path) -> float | None:
    audio_path = Path(path)
    if audio_path.suffix.casefold() != ".wav":
        return None
    with wave.open(str(audio_path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def build_multipart(
    audio_path: str | Path, fields: dict[str, str]
) -> tuple[bytes, str]:
    path = Path(audio_path)
    boundary = f"----fieldkit-{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                str(value).encode("utf-8"),
                b"\r\n",
            ]
        )
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    chunks.extend(
        [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'.encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _error_payload(raw: bytes) -> tuple[str | None, str, dict[str, Any]]:
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, raw.decode("utf-8", errors="replace"), {}
    error = body.get("error", body)
    return error.get("code"), error.get("message", "Unknown error"), body


class SarvamClient:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        endpoint: str = API_URL,
        timeout_seconds: float = 45,
        max_attempts: int = 3,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.api_key = api_key or os.getenv("SARVAM_API_KEY")
        if not self.api_key:
            raise ValueError("SARVAM_API_KEY is not set")
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max_attempts
        self._opener = opener
        self._sleep = sleep

    def transcribe(
        self,
        audio_path: str | Path,
        *,
        model: str = "saaras:v3",
        mode: str = "transcribe",
        language_code: str = "unknown",
    ) -> LiveTranscription:
        path = Path(audio_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        duration = wav_duration(path)
        if duration is not None and duration > 30:
            raise ValueError(
                f"REST audio must be <=30 seconds; got {duration:.2f}s. Use Batch API."
            )
        body, content_type = build_multipart(
            path,
            {
                "model": model,
                "mode": mode,
                "language_code": language_code,
            },
        )
        request = urllib.request.Request(
            self.endpoint,
            data=body,
            method="POST",
            headers={
                "api-subscription-key": self.api_key,
                "Content-Type": content_type,
                "Accept": "application/json",
                "User-Agent": "sarvam-fieldkit/0.1.0",
            },
        )

        for attempt in range(1, self.max_attempts + 1):
            started = time.perf_counter()
            try:
                with self._opener(request, timeout=self.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                return LiveTranscription(
                    payload=payload,
                    latency_ms=round((time.perf_counter() - started) * 1_000, 2),
                )
            except urllib.error.HTTPError as error:
                raw = error.read()
                code, message, payload = _error_payload(raw)
                if error.code not in RETRYABLE_STATUSES or attempt == self.max_attempts:
                    raise SarvamAPIError(error.code, code, message, payload) from error
                delay = min(2 ** (attempt - 1) + random.uniform(0, 0.25), 8)
                self._sleep(delay)
            except urllib.error.URLError as error:
                if attempt == self.max_attempts:
                    raise RuntimeError(
                        f"Network error after {attempt} attempts: {error.reason}"
                    ) from error
                self._sleep(min(2 ** (attempt - 1), 8))
        raise AssertionError("unreachable")
