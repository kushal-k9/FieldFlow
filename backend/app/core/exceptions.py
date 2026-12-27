"""Domain errors raised by services, translated to HTTP responses in one place (main.py).

Services stay free of FastAPI imports, so they can be reused by the AI agent tools later.
"""


class AppError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class AuthenticationError(AppError):
    status_code = 401


class PermissionDeniedError(AppError):
    status_code = 403


class ValidationError(AppError):
    status_code = 422


class ExternalServiceError(AppError):
    """An AI provider (Groq, Kokoro) failed or returned something unusable."""

    status_code = 502


class ServiceUnavailableError(AppError):
    """A feature is not configured (e.g. missing GROQ_API_KEY)."""

    status_code = 503
