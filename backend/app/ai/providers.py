"""Provider factories, used as FastAPI dependencies.

Tests swap these with fakes via `app.dependency_overrides[get_llm] = lambda: FakeLLM()`.
"""

from functools import lru_cache

from app.ai.llm import GroqLLM, LLMProvider
from app.ai.stt import GroqWhisperSTT, STTProvider
from app.ai.tts import KokoroTTS, NullTTS, TTSProvider
from app.core.config import settings


@lru_cache
def get_stt() -> STTProvider:
    return GroqWhisperSTT(api_key=settings.GROQ_API_KEY, model=settings.GROQ_STT_MODEL)


@lru_cache
def get_llm() -> LLMProvider:
    return GroqLLM(
        api_key=settings.GROQ_API_KEY, model=settings.GROQ_LLM_MODEL, temperature=settings.LLM_TEMPERATURE
    )


@lru_cache
def get_tts() -> TTSProvider:
    if settings.TTS_PROVIDER == "kokoro":
        return KokoroTTS(voice=settings.KOKORO_VOICE, lang_code=settings.KOKORO_LANG_CODE)
    return NullTTS()
