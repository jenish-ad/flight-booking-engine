import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.routes import users
from app.core.db import get_session
from app.crud.users import create_user
from app.models.users import UserInDB
from app.utils.security import verify_password

EMAIL = "traveller@example.com"
OLD = "old-password"


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.include_router(users.router)

    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    with Session(engine) as db:
        create_user(db, EMAIL, OLD)
    with TestClient(app) as client:
        token = client.post("/token", data={"username": EMAIL, "password": OLD}).json()
        client.headers["Authorization"] = f"Bearer {token['access_token']}"
        yield client


def change(client, old=OLD, new="new-password", confirm=None):
    return client.post(
        "/change-password",
        json={
            "old_password": old,
            "new_password": new,
            "confirm_password": confirm or new,
        },
    )


def test_me_returns_the_account(client):
    body = client.get("/users/me").json()
    assert body["email"] == EMAIL
    assert "password" not in body


def test_change_password(client, engine):
    response = change(client)

    assert response.status_code == 200
    with Session(engine) as db:
        user = db.exec(select(UserInDB).where(UserInDB.email == EMAIL)).one()
    assert verify_password("new-password", user.password)
    login = client.post("/token", data={"username": EMAIL, "password": "new-password"})
    assert login.status_code == 200


def test_wrong_current_password(client):
    response = change(client, old="not-it")
    assert response.status_code == 400
    assert "current password is incorrect" in response.json()["detail"]


def test_new_password_must_differ(client):
    assert change(client, new=OLD).status_code == 400


@pytest.mark.parametrize(
    ("new", "confirm"), [("short", "short"), ("new-password", "other-password")]
)
def test_new_password_is_validated(client, new, confirm):
    assert change(client, new=new, confirm=confirm).status_code == 422


def test_requires_login(client):
    del client.headers["Authorization"]
    assert change(client).status_code == 401
