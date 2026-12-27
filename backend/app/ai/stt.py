"""Speech-to-text providers."""

import logging
from typing import Protocol

from app.core.exceptions import ExternalServiceError, ServiceUnavailableError

logger = logging.getLogger(__name__)

# A short hint helps Whisper spell domain words and equipment codes correctly.
STT_PROMPT = "Maintenance report from a field technician. Equipment codes look like PUMP-301, HVAC-12, GEN-02."


class STTProvider(Protocol):
    def transcribe(self, audio: bytes, filename: str) -> str: ...


class GroqWhisperSTT:
    def __init__(self, api_key: str | None, model: str):
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        if not self.api_key:
            raise ServiceUnavailableError("Speech-to-text is not configured (set GROQ_API_KEY)")
        if self._client is None:
            from groq import Groq

            self._client = Groq(api_key=self.api_key, max_retries=2, timeout=60)
        return self._client

    def transcribe(self, audio: bytes, filename: str) -> str:
        from groq import GroqError

        try:
            result = self.client.audio.transcriptions.create(
                file=(filename, audio),
                model=self.model,
                prompt=STT_PROMPT,
                response_format="json",
                language="en",
                temperature=0.0,
            )
        except GroqError as exc:
            logger.warning("Groq transcription failed: %s", type(exc).__name__)
            raise ExternalServiceError("Speech recognition failed. Please try again.") from exc
        return (result.text or "").strip()
