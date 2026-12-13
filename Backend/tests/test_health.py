from fastapi.testclient import TestClient

from app.main import app


def test_root_returns_health_message():
    # No `with` block: the lifespan (database, Redis) doesn't run for this check.
    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Flight Booking API"}
