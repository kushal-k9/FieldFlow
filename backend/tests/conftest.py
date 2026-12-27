"""Shared test fixtures.

Tests run against PostgreSQL when TEST_DATABASE_URL is set (as in CI),
otherwise against an in-memory SQLite database so they work with zero setup.
External AI services are never called: STT, LLM and TTS are replaced with fakes.
"""

import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["ENVIRONMENT"] = "test"
os.environ["GROQ_API_KEY"] = ""

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.llm import LLMResponse, ToolCall
from app.ai.providers import get_llm, get_stt, get_tts
from app.core.security import create_access_token, hash_password
from app.db.models import Base
from app.db.session import get_db
from app.main import app
from app.modules.equipment.models import Equipment
from app.modules.users.models import User, UserRole

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")

if TEST_DATABASE_URL.startswith("sqlite"):
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")
else:
    engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# --------------------------------------------------------------------------- fake AI providers


class FakeSTT:
    def __init__(self, text: str = "The pump on floor three is making a loud noise"):
        self.text = text
        self.calls = 0

    def transcribe(self, audio: bytes, filename: str) -> str:
        self.calls += 1
        return self.text


class FakeLLM:
    """Returns scripted responses in order. Each item is a reply string or a list of tool calls."""

    def __init__(self, script: list | None = None):
        self.script = list(script or [])
        self.requests: list[list[dict]] = []

    def chat(self, messages, tools):
        self.requests.append(messages)
        step = self.script.pop(0) if self.script else "Okay."
        if isinstance(step, str):
            return LLMResponse(content=step)
        return LLMResponse(
            content=None,
            tool_calls=[
                ToolCall(id=f"call_{i}", name=name, arguments=args if isinstance(args, str) else json.dumps(args))
                for i, (name, args) in enumerate(step)
            ],
        )


class FakeTTS:
    name = "fake"

    def synthesize(self, text: str) -> bytes | None:
        return b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 24


# --------------------------------------------------------------------------- fixtures


@pytest.fixture
def db() -> Iterator[Session]:
    Base.metadata.create_all(engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def fake_stt() -> FakeSTT:
    return FakeSTT()


@pytest.fixture
def client(db: Session, fake_llm: FakeLLM, fake_stt: FakeSTT) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_llm] = lambda: fake_llm
    app.dependency_overrides[get_stt] = lambda: fake_stt
    app.dependency_overrides[get_tts] = lambda: FakeTTS()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_user(db: Session, role: UserRole = UserRole.TECHNICIAN, email: str | None = None) -> User:
    user = User(
        full_name=f"Test {role.value.title()}",
        email=email or f"{role.value}@example.com",
        hashed_password=hash_password("Password123"),
        role=role,
    )
    db.add(user)
    db.commit()
    return user


def auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def technician(db: Session) -> User:
    return make_user(db, UserRole.TECHNICIAN)


@pytest.fixture
def supervisor(db: Session) -> User:
    return make_user(db, UserRole.SUPERVISOR)


@pytest.fixture
def admin(db: Session) -> User:
    return make_user(db, UserRole.ADMIN)


@pytest.fixture
def pump(db: Session) -> Equipment:
    equipment = Equipment(
        equipment_code="PUMP-301", name="Chilled water pump", location="Floor 3, plant room", category="pump"
    )
    db.add(equipment)
    db.commit()
    return equipment


def register_and_login(client: TestClient, email: str = "tech@example.com") -> dict[str, str]:
    """Helper: create a user through the API and return an Authorization header."""
    client.post(
        "/api/auth/register",
        json={"full_name": "Test Tech", "email": email, "password": "Password123"},
    )
    response = client.post("/api/auth/login", data={"username": email, "password": "Password123"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
