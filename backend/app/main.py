"""Application entry point: builds the FastAPI app and wires up middleware, errors and routes."""

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.db.models  # noqa: F401  (registers all ORM models)
from app.ai.providers import get_tts
from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import AppError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("fieldflow")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the Kokoro model in the background so the first spoken reply isn't slow.
    if settings.TTS_PROVIDER == "kokoro" and settings.ENVIRONMENT != "test":
        threading.Thread(target=lambda: get_tts().synthesize("Ready."), daemon=True).start()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description="AI voice-powered maintenance management API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(api_router, prefix=settings.API_PREFIX)
    return app


app = create_app()
