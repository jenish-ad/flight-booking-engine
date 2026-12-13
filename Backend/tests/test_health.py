from fastapi.testclient import TestClient

from app.main import app


def test_root_returns_health_message():
    # No `with` block: the lifespan (database, Redis) doesn't run for this check.
    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Flight Booking API"}


def test_cors_origins_are_read_from_env(monkeypatch):
    from app.core.config import get_cors_origins

    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("CORS_ORIGINS", " http://localhost:3000 ,,http://localhost ")

    assert get_cors_origins() == ["http://localhost:3000", "http://localhost"]


def test_cors_origins_default_to_none(monkeypatch):
    from app.core.config import get_cors_origins

    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    assert get_cors_origins() == []
