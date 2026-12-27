from pydantic import BaseModel, Field


class TranscriptionResponse(BaseModel):
    text: str


class RespondRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = None


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class ToolEventRead(BaseModel):
    tool: str
    ok: bool
    status: str
    detail: str | None = None
    ticket_number: str | None = None


class AgentReplyResponse(BaseModel):
    conversation_id: int
    reply: str
    actions: list[ToolEventRead]


class VoiceTurnResponse(AgentReplyResponse):
    transcript: str
    audio_base64: str | None = Field(default=None, description="WAV audio of the reply, if server TTS is available")
    audio_mime: str | None = None
    tts_provider: str
