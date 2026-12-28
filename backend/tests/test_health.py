from sqlalchemy.exc import OperationalError

from app.core.database import get_db
from app.main import app


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_returns_503_and_hides_error_detail_when_db_down(client):
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError(
                "SELECT 1",
                {},
                Exception("password=super-secret host=db.internal"),
            )

    def broken_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "error"}
    assert "super-secret" not in response.text
    assert "db.internal" not in response.text


def test_cors_preflight_for_configured_origin(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
