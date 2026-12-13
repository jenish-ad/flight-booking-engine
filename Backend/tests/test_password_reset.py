from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.routes import users
from app.core.db import get_session
from app.crud.users import create_user
from app.models.users import UserInDB
from app.utils.security import hash_reset_token, verify_password

EMAIL = "traveller@example.com"


@pytest.fixture
def sent(monkeypatch):
    """Capture reset emails instead of sending them."""
    emails = []

    async def fake_send(email, link):
        emails.append((email, link))

    monkeypatch.setattr(users, "send_password_reset_email", fake_send)
    return emails


@pytest.fixture
def client(engine, sent):
    app = FastAPI()
    app.include_router(users.router)

    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    with Session(engine) as db:
        create_user(db, EMAIL, "old-password")
    with TestClient(app) as client:
        yield client


def request_link(client, sent) -> str:
    response = client.post("/forgot-password", json={"email": EMAIL})
    assert response.status_code == 200
    _, link = sent[-1]
    return parse_qs(urlparse(link).query)["token"][0]


def stored_user(engine) -> UserInDB:
    with Session(engine) as db:
        return db.exec(select(UserInDB).where(UserInDB.email == EMAIL)).one()


def test_forgot_password_emails_a_link_and_stores_only_a_hash(client, sent, engine):
    token = request_link(client, sent)

    email, link = sent[0]
    assert email == EMAIL
    assert link.startswith("http://localhost:3000/reset-password?token=")
    user = stored_user(engine)
    assert user.reset_token_hash == hash_reset_token(token)
    assert token not in user.reset_token_hash


def test_unknown_email_gets_the_same_answer_and_no_email(client, sent):
    known = client.post("/forgot-password", json={"email": EMAIL}).json()
    unknown = client.post("/forgot-password", json={"email": "nobody@example.com"})

    assert unknown.status_code == 200
    assert unknown.json() == known
    assert len(sent) == 1


def test_verify_reset_token(client, sent):
    token = request_link(client, sent)

    assert client.get(f"/verify-reset-token/{token}").json()["valid"] is True
    assert client.get("/verify-reset-token/not-a-token").json()["valid"] is False


def test_reset_password_changes_it_and_uses_up_the_token(client, sent, engine):
    token = request_link(client, sent)
    body = {
        "token": token,
        "new_password": "new-password",
        "confirm_password": "new-password",
    }

    response = client.post("/reset-password", json=body)

    assert response.status_code == 200
    user = stored_user(engine)
    assert verify_password("new-password", user.password)
    assert user.reset_token_hash is None
    # A second use of the same link fails.
    assert client.post("/reset-password", json=body).status_code == 400
    assert client.get(f"/verify-reset-token/{token}").json()["valid"] is False


def test_only_the_latest_link_works(client, sent):
    first = request_link(client, sent)
    second = request_link(client, sent)

    assert client.get(f"/verify-reset-token/{first}").json()["valid"] is False
    assert client.get(f"/verify-reset-token/{second}").json()["valid"] is True


def test_expired_token_is_rejected(client, sent, engine):
    token = request_link(client, sent)
    with Session(engine) as db:
        user = db.exec(select(UserInDB).where(UserInDB.email == EMAIL)).one()
        user.reset_token_expires = datetime.now(UTC) - timedelta(minutes=1)
        db.add(user)
        db.commit()

    assert client.get(f"/verify-reset-token/{token}").json()["valid"] is False
    response = client.post(
        "/reset-password",
        json={
            "token": token,
            "new_password": "new-password",
            "confirm_password": "new-password",
        },
    )
    assert response.status_code == 400


@pytest.mark.parametrize(
    ("new_password", "confirm_password"),
    [("short", "short"), ("new-password", "different-password")],
)
def test_new_password_is_validated(client, sent, new_password, confirm_password):
    token = request_link(client, sent)
    response = client.post(
        "/reset-password",
        json={
            "token": token,
            "new_password": new_password,
            "confirm_password": confirm_password,
        },
    )
    assert response.status_code == 422
