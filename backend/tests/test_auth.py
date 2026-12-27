from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.users.models import User, UserRole
from tests.conftest import register_and_login


def test_health(client: TestClient):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_creates_technician(client: TestClient):
    response = client.post(
        "/api/auth/register",
        json={"full_name": "Jane Doe", "email": "Jane@Example.com", "password": "Password123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "jane@example.com"  # normalized
    assert body["role"] == "technician"
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client: TestClient):
    payload = {"full_name": "Jane Doe", "email": "jane@example.com", "password": "Password123"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


def test_register_rejects_short_password(client: TestClient):
    response = client.post(
        "/api/auth/register",
        json={"full_name": "Jane Doe", "email": "jane@example.com", "password": "short"},
    )
    assert response.status_code == 422


def test_password_is_hashed(client: TestClient, db: Session):
    register_and_login(client)
    user = db.query(User).one()
    assert user.hashed_password != "Password123"
    assert user.hashed_password.startswith("$argon2")


def test_login_and_me(client: TestClient):
    headers = register_and_login(client)
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "tech@example.com"


def test_login_wrong_password_returns_401(client: TestClient):
    register_and_login(client)
    response = client.post(
        "/api/auth/login", data={"username": "tech@example.com", "password": "WrongPass123"}
    )
    assert response.status_code == 401


def test_me_requires_token(client: TestClient):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_invalid_token(client: TestClient):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_list_users_forbidden_for_technician(client: TestClient):
    headers = register_and_login(client)
    assert client.get("/api/users", headers=headers).status_code == 403


def test_list_users_allowed_for_admin(client: TestClient, db: Session):
    headers = register_and_login(client, "boss@example.com")
    db.query(User).filter_by(email="boss@example.com").update({"role": UserRole.ADMIN})
    db.commit()
    response = client.get("/api/users", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 1
