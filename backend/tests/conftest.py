import atexit
import itertools
import os
import shutil
import tempfile
from pathlib import Path

# Pakai SQLite sementara supaya test tidak butuh MySQL/Postgres dan tidak
# menyentuh database lokal. Env harus diset sebelum modul app di-import.
_TMP_DIR = Path(tempfile.mkdtemp(prefix="papibros-tests-"))
atexit.register(shutil.rmtree, _TMP_DIR, ignore_errors=True)

os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["JWT_SECRET"] = "test-only-secret-key-0123456789abcdef"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
os.environ["CORS_ORIGINS"] = "http://testserver,http://localhost:5173"
os.environ["GOOGLE_CLIENT_ID"] = ""
os.environ["PUBLIC_HOST"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.api.routes.rooms import ROOMS  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_database  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def reset_state():
    ROOMS.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    yield
    ROOMS.clear()


@pytest.fixture
def register_user(client):
    counter = itertools.count(1)

    def _register(username=None, password="password123", email=None):
        username = username or f"player{next(counter)}"
        payload = {"username": username, "password": password}
        if email is not None:
            payload["email"] = email
        response = client.post("/auth/register", json=payload)
        assert response.status_code == 201, response.text
        login = client.post(
            "/auth/login", json={"username": username, "password": password}
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        return {
            "id": response.json()["id"],
            "username": username,
            "password": password,
            "token": token,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    return _register
