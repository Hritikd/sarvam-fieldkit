import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

from fieldkit.sarvam import SarvamAPIError, SarvamClient, build_multipart


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


class SarvamClientTests(unittest.TestCase):
    def test_multipart_contains_fields_and_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "sample.mp3"
            audio.write_bytes(b"audio-bytes")
            body, content_type = build_multipart(
                audio, {"model": "saaras:v3", "mode": "codemix"}
            )
        self.assertIn(b"saaras:v3", body)
        self.assertIn(b"audio-bytes", body)
        self.assertIn(b'filename="sample.mp3"', body)
        self.assertIn("multipart/form-data; boundary=", content_type)

    def test_live_response_is_returned(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "sample.mp3"
            audio.write_bytes(b"audio")
            client = SarvamClient(
                api_key="test",
                opener=lambda *_args, **_kwargs: FakeResponse({"transcript": "hello"}),
            )
            result = client.transcribe(audio)
        self.assertEqual(result.payload["transcript"], "hello")

    def test_invalid_key_is_not_retried(self):
        attempts = []

        def opener(request, timeout):
            attempts.append((request, timeout))
            raise urllib.error.HTTPError(
                request.full_url,
                403,
                "Forbidden",
                {},
                io.BytesIO(
                    b'{"error":{"code":"invalid_api_key_error","message":"bad key"}}'
                ),
            )

        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "sample.mp3"
            audio.write_bytes(b"audio")
            client = SarvamClient(
                api_key="bad", opener=opener, sleep=lambda _delay: None
            )
            with self.assertRaises(SarvamAPIError) as context:
                client.transcribe(audio)
        self.assertEqual(context.exception.status, 403)
        self.assertEqual(len(attempts), 1)

    def test_rate_limit_is_retried(self):
        attempts = []
        sleeps = []

        def opener(request, timeout):
            attempts.append((request, timeout))
            if len(attempts) == 1:
                raise urllib.error.HTTPError(
                    request.full_url,
                    429,
                    "Too Many Requests",
                    {},
                    io.BytesIO(
                        b'{"error":{"code":"rate_limit_exceeded_error","message":"slow down"}}'
                    ),
                )
            return FakeResponse({"transcript": "recovered"})

        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "sample.mp3"
            audio.write_bytes(b"audio")
            client = SarvamClient(api_key="test", opener=opener, sleep=sleeps.append)
            result = client.transcribe(audio)
        self.assertEqual(result.payload["transcript"], "recovered")
        self.assertEqual(len(attempts), 2)
        self.assertEqual(len(sleeps), 1)


if __name__ == "__main__":
    unittest.main()
