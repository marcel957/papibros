from datetime import timedelta
from urllib.error import URLError

import pytest
from jose import jwt

from app.api.routes import auth as auth_routes
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import create_access_token, hash_password, verify_password
from app.models.player import Player


def _google_info(**overrides):
    info = {
        "aud": "google-client-id",
        "email_verified": "true",
        "exp": 4_102_444_800,
        "email": "New.User@Gmail.com",
        "name": "New User",
        "sub": "google-sub-123",
    }
    info.update(overrides)
    return info


def test_register_and_login_return_username(client):
    register = client.post(
        "/auth/register",
        json={"username": "alice", "password": "password123"},
    )
    assert register.status_code == 201
    assert register.json()["username"] == "alice"
    assert register.json()["email"] is None

    login = client.post(
        "/auth/login", json={"username": "alice", "password": "password123"}
    )
    assert login.status_code == 200
    body = login.json()
    assert body["token_type"] == "bearer"
    assert body["username"] == "alice"
    assert body["access_token"]


def test_register_duplicate_username_and_email(client):
    first = client.post(
        "/auth/register",
        json={"username": "alice", "password": "password123", "email": "Alice@Example.com"},
    )
    assert first.status_code == 201
    assert first.json()["email"] == "alice@example.com"

    duplicate_username = client.post(
        "/auth/register", json={"username": "alice", "password": "password456"}
    )
    assert duplicate_username.status_code == 400

    duplicate_email = client.post(
        "/auth/register",
        json={"username": "bob", "password": "password456", "email": "alice@example.com"},
    )
    assert duplicate_email.status_code == 400


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "ab", "password": "password123"},
        {"username": "bad name", "password": "password123"},
        {"username": "alice", "password": "short"},
        {"username": "alice", "password": "x" * 73},
        {"username": "alice", "password": "password123", "email": "bukan-email"},
        {"username": "alice", "password": "password123", "email": "a@b"},
    ],
)
def test_register_rejects_invalid_input(client, payload):
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 422


def test_login_rejects_wrong_password_and_unknown_user(client, register_user):
    register_user("alice")
    wrong = client.post(
        "/auth/login", json={"username": "alice", "password": "wrong-password"}
    )
    assert wrong.status_code == 401
    unknown = client.post(
        "/auth/login", json={"username": "nobody", "password": "password123"}
    )
    assert unknown.status_code == 401


def test_inactive_user_cannot_login_or_use_token(client, register_user):
    user = register_user("alice")
    with SessionLocal() as db:
        player = db.query(Player).filter(Player.username == "alice").one()
        player.is_active = False
        db.commit()

    login = client.post(
        "/auth/login", json={"username": "alice", "password": "password123"}
    )
    assert login.status_code == 403
    me = client.get("/levels", headers=user["headers"])
    assert me.status_code == 403


def test_protected_routes_require_valid_bearer_token(client, register_user):
    register_user("alice")

    missing = client.get("/levels")
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert client.get("/levels", headers={"Authorization": "Bearer invalid"}).status_code == 401

    expired = create_access_token({"sub": "alice"}, expires_delta=timedelta(seconds=-1))
    assert client.get("/levels", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    no_exp = jwt.encode({"sub": "alice"}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    assert client.get("/levels", headers={"Authorization": f"Bearer {no_exp}"}).status_code == 401

    ghost = create_access_token({"sub": "ghost"})
    assert client.get("/levels", headers={"Authorization": f"Bearer {ghost}"}).status_code == 401


def test_password_hash_and_verify_roundtrip():
    hashed = hash_password("password123")
    assert hashed != "password123"
    assert verify_password("password123", hashed) is True
    assert verify_password("wrong", hashed) is False
    assert verify_password("password123", "not-a-bcrypt-hash") is False


def test_google_login_requires_configuration(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    response = client.post("/auth/google", json={"id_token": "dummy"})
    assert response.status_code == 503


def test_google_login_creates_user_and_returns_working_token(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client-id")
    monkeypatch.setattr(
        auth_routes, "_fetch_google_token_info", lambda token: _google_info()
    )

    response = client.post("/auth/google", json={"id_token": "dummy"})
    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "new.user"
    assert body["access_token"]

    levels = client.get(
        "/levels", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert levels.status_code == 200
    with SessionLocal() as db:
        player = db.query(Player).filter(Player.email == "new.user@gmail.com").one()
        assert player.username == "new.user"


@pytest.mark.parametrize(
    "info",
    [
        _google_info(aud="other-client"),
        _google_info(email_verified="false"),
        _google_info(exp=1),
        _google_info(sub=""),
    ],
)
def test_google_login_rejects_untrusted_token(client, monkeypatch, info):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client-id")
    monkeypatch.setattr(auth_routes, "_fetch_google_token_info", lambda token: info)
    response = client.post("/auth/google", json={"id_token": "dummy"})
    assert response.status_code == 401


def test_google_token_info_network_error_returns_401(monkeypatch):
    def fail(*args, **kwargs):
        raise URLError("network down")

    monkeypatch.setattr(auth_routes.urllib.request, "urlopen", fail)
    with pytest.raises(auth_routes.HTTPException) as exc:
        auth_routes._fetch_google_token_info("dummy")
    assert exc.value.status_code == 401
