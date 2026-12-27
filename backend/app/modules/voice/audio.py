"""Validation for uploaded audio: MIME type, size and the file's real signature."""

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import ValidationError

ALLOWED_TYPES = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/m4a": "m4a",
    "video/webm": "webm",  # some browsers label audio-only WebM recordings this way
}

MIN_BYTES = 1_000  # shorter than this is a click, not speech


def _looks_like_audio(data: bytes) -> bool:
    """Check magic bytes so a renamed .exe can't pass as audio just by its MIME header."""
    head = data[:12]
    return (
        head.startswith(b"\x1a\x45\xdf\xa3")  # WebM / Matroska
        or head.startswith(b"OggS")
        or (head.startswith(b"RIFF") and head[8:12] == b"WAVE")
        or head.startswith(b"ID3")
        or head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")  # MP3 frame
        or head[4:8] == b"ftyp"  # MP4 / M4A
    )


async def read_audio(upload: UploadFile) -> tuple[bytes, str]:
    """Return (bytes, filename) or raise a 422 explaining what's wrong."""
    content_type = (upload.content_type or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_TYPES:
        raise ValidationError(f"Unsupported audio type '{content_type or 'unknown'}'. Use webm, ogg, wav, mp3 or m4a.")

    data = await upload.read(settings.MAX_AUDIO_BYTES + 1)
    if len(data) > settings.MAX_AUDIO_BYTES:
        raise ValidationError(f"Audio is too large (max {settings.MAX_AUDIO_BYTES // (1024 * 1024)} MB)")
    if len(data) < MIN_BYTES:
        raise ValidationError("The recording is empty or too short. Hold the button and speak.")
    if not _looks_like_audio(data):
        raise ValidationError("The uploaded file is not a valid audio recording")

    return data, f"recording.{ALLOWED_TYPES[content_type]}"
