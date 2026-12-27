"""The voice pipeline: audio -> text -> agent -> text -> audio.

Each step is a separate function so it can be called on its own (the /transcribe, /respond
and /synthesize endpoints) or chained together (/turn).
"""

import base64

from sqlalchemy.orm import Session

from app.ai.llm import LLMProvider
from app.ai.stt import STTProvider
from app.ai.tts import TTSProvider
from app.core.exceptions import ValidationError
from app.modules.assistant.agent import AgentResult, run_agent
from app.modules.conversations import service as conversation_service
from app.modules.conversations.models import Conversation, MessageType
from app.modules.users.models import User
from app.modules.voice.events import manager


def transcribe(stt: STTProvider, audio: bytes, filename: str) -> str:
    text = stt.transcribe(audio, filename)
    if not text:
        raise ValidationError("I couldn't hear any speech in that recording. Please try again.")
    return text


def get_or_create_conversation(db: Session, user: User, conversation_id: int | None) -> Conversation:
    if conversation_id is None:
        return conversation_service.create_conversation(db, user)
    return conversation_service.get_user_conversation(db, user, conversation_id)


def respond(
    db: Session,
    user: User,
    llm: LLMProvider,
    conversation: Conversation,
    text: str,
    message_type: MessageType = MessageType.TEXT,
) -> AgentResult:
    emit = manager.emitter(conversation.id)
    result = run_agent(db, user, conversation, text, llm, message_type=message_type, emit=emit)
    emit("reply", {"text": result.reply})
    return result


def synthesize(tts: TTSProvider, text: str) -> str | None:
    """Return base64-encoded WAV, or None if server-side TTS isn't available."""
    audio = tts.synthesize(text)
    return base64.b64encode(audio).decode() if audio else None


def voice_turn(
    db: Session,
    user: User,
    stt: STTProvider,
    llm: LLMProvider,
    tts: TTSProvider,
    conversation: Conversation,
    audio: bytes,
    filename: str,
) -> tuple[str, AgentResult, str | None]:
    emit = manager.emitter(conversation.id)

    emit("transcribing", {})
    transcript = transcribe(stt, audio, filename)
    emit("transcript", {"text": transcript})

    result = respond(db, user, llm, conversation, transcript, MessageType.VOICE)

    emit("synthesizing", {})
    audio_base64 = synthesize(tts, result.reply)
    emit("done", {})
    return transcript, result, audio_base64
