"""Collects every module's router under the /api prefix. New modules register here."""

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.db.session import DbSession
from app.modules.auth.router import router as auth_router
from app.modules.conversations.router import router as conversations_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.equipment.router import router as equipment_router
from app.modules.knowledge.router import router as knowledge_router
from app.modules.tickets.router import router as tickets_router
from app.modules.users.router import router as users_router
from app.modules.voice.router import router as voice_router
from app.modules.voice.router import ws_router

api_router = APIRouter()
for router in (
    auth_router,
    users_router,
    equipment_router,
    tickets_router,
    conversations_router,
    voice_router,
    ws_router,
    dashboard_router,
    knowledge_router,
):
    api_router.include_router(router)


@api_router.get("/health", tags=["Health"])
def health(db: DbSession):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "database": "ok",
        "ai_configured": bool(settings.GROQ_API_KEY),
        "tts_provider": settings.TTS_PROVIDER,
    }
