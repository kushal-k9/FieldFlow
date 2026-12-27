from typing import Annotated

import anyio
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, WebSocket, WebSocketDisconnect, status

from app.ai.llm import LLMProvider
from app.ai.providers import get_llm, get_stt, get_tts
from app.ai.stt import STTProvider
from app.ai.tts import TTSProvider
from app.core.exceptions import ServiceUnavailableError
from app.core.rate_limit import voice_limiter
from app.core.security import decode_access_token
from app.db.session import DbSession
from app.modules.assistant.agent import AgentResult
from app.modules.auth.dependencies import CurrentUser
from app.modules.conversations import repository as conversation_repo
from app.modules.voice import service
from app.modules.voice.audio import read_audio
from app.modules.voice.events import manager
from app.modules.voice.schemas import (
    AgentReplyResponse,
    RespondRequest,
    SynthesizeRequest,
    ToolEventRead,
    TranscriptionResponse,
    VoiceTurnResponse,
)

router = APIRouter(prefix="/voice", tags=["Voice"], dependencies=[Depends(voice_limiter)])
ws_router = APIRouter(tags=["Voice"])

STT = Annotated[STTProvider, Depends(get_stt)]
LLM = Annotated[LLMProvider, Depends(get_llm)]
TTS = Annotated[TTSProvider, Depends(get_tts)]


def _actions(result: AgentResult) -> list[ToolEventRead]:
    actions = []
    for event in result.events:
        ticket = (event.data or {}).get("ticket") or {}
        actions.append(
            ToolEventRead(
                tool=event.tool,
                ok=event.ok,
                status=event.status,
                detail=event.detail,
                ticket_number=ticket.get("ticket_number"),
            )
        )
    return actions


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe(_: CurrentUser, stt: STT, audio: UploadFile = File(...)):
    data, filename = await read_audio(audio)
    text = await anyio.to_thread.run_sync(service.transcribe, stt, data, filename)
    return TranscriptionResponse(text=text)


@router.post("/respond", response_model=AgentReplyResponse)
def respond(data: RespondRequest, db: DbSession, user: CurrentUser, llm: LLM):
    """Text in, agent reply out (no audio). Handy for typing instead of speaking."""
    conversation = service.get_or_create_conversation(db, user, data.conversation_id)
    result = service.respond(db, user, llm, conversation, data.text.strip())
    return AgentReplyResponse(conversation_id=conversation.id, reply=result.reply, actions=_actions(result))


@router.post("/synthesize", responses={200: {"content": {"audio/wav": {}}}})
def synthesize(data: SynthesizeRequest, _: CurrentUser, tts: TTS):
    audio = tts.synthesize(data.text)
    if audio is None:
        raise ServiceUnavailableError("Server text-to-speech is not available; use browser speech instead")
    return Response(content=audio, media_type="audio/wav")


@router.post("/turn", response_model=VoiceTurnResponse)
async def voice_turn(
    db: DbSession,
    user: CurrentUser,
    stt: STT,
    llm: LLM,
    tts: TTS,
    audio: UploadFile = File(...),
    conversation_id: int | None = Form(None),
):
    """One complete voice turn: audio -> transcript -> agent (+tools) -> spoken reply."""
    data, filename = await read_audio(audio)
    conversation = service.get_or_create_conversation(db, user, conversation_id)
    # The pipeline is blocking (HTTP calls, DB, TTS), so run it in a worker thread.
    transcript, result, audio_base64 = await anyio.to_thread.run_sync(
        service.voice_turn, db, user, stt, llm, tts, conversation, data, filename
    )
    return VoiceTurnResponse(
        conversation_id=conversation.id,
        transcript=transcript,
        reply=result.reply,
        actions=_actions(result),
        audio_base64=audio_base64,
        audio_mime="audio/wav" if audio_base64 else None,
        tts_provider=tts.name if audio_base64 else "browser",
    )


@ws_router.websocket("/ws/conversations/{conversation_id}")
async def conversation_events(websocket: WebSocket, conversation_id: int, db: DbSession):
    """Live events for one conversation. Browsers can't set headers on WebSockets, so the JWT
    comes as ?token=... and is checked before the connection is accepted."""
    subject = decode_access_token(websocket.query_params.get("token", ""))
    conversation = conversation_repo.get_by_id(db, conversation_id)
    allowed = bool(subject and subject.isdigit() and conversation and conversation.user_id == int(subject))
    db.close()  # don't hold a DB connection for the lifetime of the socket
    if not allowed:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(conversation_id, websocket)
    try:
        await websocket.send_json({"type": "connected", "conversation_id": conversation_id})
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(conversation_id, websocket)
