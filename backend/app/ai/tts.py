"""Text-to-speech providers.

KokoroTTS runs the open-source Kokoro-82M model locally (needs `pip install -r requirements-tts.txt`,
Python 3.10-3.12). If it isn't installed, `synthesize()` returns None and the frontend falls back
to the browser's built-in speech synthesis.
"""

import io
import logging
import re
import threading
import wave
from typing import Protocol

logger = logging.getLogger(__name__)

SAMPLE_RATE = 24_000  # Kokoro outputs 24 kHz mono audio


class TTSProvider(Protocol):
    name: str

    def synthesize(self, text: str) -> bytes | None:
        """Return WAV bytes, or None when speech can't be generated."""
        ...


class NullTTS:
    name = "browser"

    def synthesize(self, text: str) -> bytes | None:
        return None


class KokoroTTS:
    name = "kokoro"

    def __init__(self, voice: str, lang_code: str):
        self.voice = voice
        self.lang_code = lang_code
        self._pipeline = None
        self._unavailable = False
        self._lock = threading.Lock()

    def _load(self):
        """Load the model once, on first use (it takes a few seconds)."""
        with self._lock:
            if self._pipeline is None and not self._unavailable:
                try:
                    from kokoro import KPipeline

                    self._pipeline = KPipeline(lang_code=self.lang_code)
                    logger.info("Kokoro TTS loaded (voice=%s)", self.voice)
                except Exception as exc:  # ImportError, missing model files, etc.
                    self._unavailable = True
                    logger.warning("Kokoro TTS unavailable, using browser speech instead: %s", exc)
        return self._pipeline

    def synthesize(self, text: str) -> bytes | None:
        pipeline = self._load()
        text = clean_for_speech(text)
        if pipeline is None or not text:
            return None
        try:
            import numpy as np

            chunks = [np.asarray(audio, dtype=np.float32) for _, _, audio in pipeline(text, voice=self.voice)]
            if not chunks:
                return None
            return to_wav(np.concatenate(chunks))
        except Exception:
            logger.exception("Kokoro synthesis failed")
            return None


def to_wav(samples) -> bytes:
    """Convert float samples in [-1, 1] to 16-bit PCM WAV bytes."""
    import numpy as np

    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


def clean_for_speech(text: str) -> str:
    """Strip markdown so the voice doesn't read out asterisks and hashes."""
    text = re.sub(r"[*_`#>]+", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()
