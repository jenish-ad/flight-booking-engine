from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from typer.testing import CliRunner

import manage
from app.api.routes import admin, users
from app.core.db import get_session
from app.core.roles import ADMIN_PERMISSIONS, Perm
from app.crud.permissions import (
    add_user_to_group,
    ensure_group,
    get_user_permissions,
)
from app.crud.users import create_user, get_user_by_email
from app.models.orders import Order
from app.models.permissions import (
    Group,
    GroupPermission,
    Permission,
    UserPermission,
)
from app.utils.security import verify_password

PASSWORD = "a-good-password"
runner = CliRunner()


@pytest.fixture
def app(engine):
    app = FastAPI()
    app.include_router(users.router)
    app.include_router(admin.router)

    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    return app


@pytest.fixture
def cli(engine, monkeypatch):
    monkeypatch.setattr(manage, "open_session", lambda: Session(engine))

    def run(*args, input=None):
        return runner.invoke(manage.app, list(args), input=input)

    return run


def sign_up(engine, email, *, admin=False, superuser=False, active=True):
    with Session(engine) as db:
        user = create_user(db, email, PASSWORD)
        user.is_superuser = superuser
        user.is_active = active
        if admin:
            add_user_to_group(db, user, manage.ensure_admin_group(db))
        db.add(user)
        db.commit()
        return user.id


def signed_in(app, email):
    client = TestClient(app)
    response = client.post("/token", data={"username": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return client


# --- /users/me and sign-in ---------------------------------------------------


@pytest.mark.parametrize(
    ("flags", "is_admin"),
    [({}, False), ({"admin": True}, True), ({"superuser": True}, True)],
)
def test_me_says_whether_the_user_is_an_admin(app, engine, flags, is_admin):
    sign_up(engine, "u@example.com", **flags)
    body = signed_in(app, "u@example.com").get("/users/me").json()
    assert body["is_admin"] is is_admin


def test_deactivated_user_cannot_sign_in(app, engine):
    sign_up(engine, "gone@example.com", active=False)
    response = TestClient(app).post(
        "/token", data={"username": "gone@example.com", "password": PASSWORD}
    )
    assert response.status_code == 403


def test_deactivating_a_user_stops_their_token_at_once(app, engine):
    sign_up(engine, "soon@example.com")
    client = signed_in(app, "soon@example.com")
    with Session(engine) as db:
        user = get_user_by_email(db, "soon@example.com")
        user.is_active = False
        db.add(user)
        db.commit()
    assert client.get("/users/me").status_code == 401


# --- permissions --------------------------------------------------------------


def test_direct_and_group_permissions_are_combined(engine):
    user_id = sign_up(engine, "mixed@example.com")
    with Session(engine) as db:
        group = ensure_group(db, "Support", "", {Perm.VIEW_ORDERS: ""})
        add_user_to_group(db, get_user_by_email(db, "mixed@example.com"), group)
        direct = Permission(codename=Perm.VIEW_PAYMENTS)
        db.add(direct)
        db.add(UserPermission(user_id=user_id, permission_id=direct.id))
        db.commit()
        assert get_user_permissions(db, user_id) == {
            Perm.VIEW_ORDERS,
            Perm.VIEW_PAYMENTS,
        }


def test_ensure_group_is_safe_to_rerun_and_adds_new_permissions(engine):
    with Session(engine) as db:
        ensure_group(db, "Staff", "", {Perm.VIEW_USERS: ""})
        db.commit()
        ensure_group(db, "Staff", "", {Perm.VIEW_USERS: "", Perm.VIEW_ORDERS: ""})
        db.commit()
        assert len(db.exec(select(Group)).all()) == 1
        assert len(db.exec(select(GroupPermission)).all()) == 2


# --- GET /admin/users ------------------------------------------------------------


def test_admin_users_needs_sign_in(app):
    assert TestClient(app).get("/admin/users").status_code == 401


def test_admin_users_refuses_regular_users(app, engine):
    sign_up(engine, "plain@example.com")
    response = signed_in(app, "plain@example.com").get("/admin/users")
    assert response.status_code == 403


def test_admin_users_lists_roles_and_order_counts(app, engine):
    sign_up(engine, "boss@example.com", admin=True)
    plain_id = sign_up(engine, "plain@example.com")
    sign_up(engine, "root@example.com", superuser=True)
    with Session(engine) as db:
        for n in range(2):
            db.add(
                Order(
                    user_id=plain_id,
                    duffel_order_id=f"ord_{n}",
                    booking_reference="ABC123",
                    total_amount=Decimal(100),
                    total_currency="USD",
                )
            )
        db.commit()

    body = signed_in(app, "boss@example.com").get("/admin/users").json()

    assert body["total"] == 3
    by_email = {user["email"]: user for user in body["users"]}
    assert list(by_email) == sorted(by_email)
    assert by_email["boss@example.com"]["is_admin"] is True
    assert by_email["root@example.com"]["is_admin"] is True
    assert by_email["plain@example.com"]["is_admin"] is False
    assert by_email["plain@example.com"]["order_count"] == 2
    assert by_email["boss@example.com"]["order_count"] == 0


def test_admin_users_search_and_pagination(app, engine):
    sign_up(engine, "boss@example.com", admin=True)
    for name in ("ann", "anna", "bob", "100%_real"):
        sign_up(engine, f"{name}@example.com")
    client = signed_in(app, "boss@example.com")

    body = client.get("/admin/users", params={"q": "ANN", "limit": 1}).json()
    assert body["total"] == 2
    assert [u["email"] for u in body["users"]] == ["ann@example.com"]

    # "%" and "_" are matched literally, not as SQL wildcards.
    body = client.get("/admin/users", params={"q": "%_"}).json()
    assert [u["email"] for u in body["users"]] == ["100%_real@example.com"]


# --- manage.py --------------------------------------------------------------------


def test_create_admin_makes_a_user_in_the_admins_group(cli, engine):
    result = cli("create-admin", input=f"a@example.com\n{PASSWORD}\n{PASSWORD}\n")
    assert result.exit_code == 0, result.output

    with Session(engine) as db:
        user = get_user_by_email(db, "a@example.com")
        assert verify_password(PASSWORD, user.password)
        assert not user.is_superuser
        assert get_user_permissions(db, user.id) == set(ADMIN_PERMISSIONS)


def test_create_superuser(cli, engine):
    result = cli("create-superuser", "--email", "s@example.com", "--password", PASSWORD)
    assert result.exit_code == 0, result.output
    with Session(engine) as db:
        user = get_user_by_email(db, "s@example.com")
        assert user.is_superuser
        assert get_user_permissions(db, user.id) == set()


@pytest.mark.parametrize(
    ("email", "password", "error"),
    [
        ("taken@example.com", PASSWORD, "already exists"),
        ("new@example.com", "short", "Password must be"),
        ("not-an-email", PASSWORD, "isn't a valid email"),
    ],
)
def test_create_admin_refuses_bad_input(cli, engine, email, password, error):
    sign_up(engine, "taken@example.com")
    result = cli("create-admin", "--email", email, "--password", password)
    assert result.exit_code == 1
    assert error in result.output
    with Session(engine) as db:
        # Nothing half-made: no new user, and no Admins group either.
        assert get_user_by_email(db, "new@example.com") is None
        assert db.exec(select(Group)).first() is None


def test_grant_and_revoke_admin(cli, engine, app):
    sign_up(engine, "member@example.com")

    assert cli("grant-admin", "member@example.com").exit_code == 0
    again = cli("grant-admin", "member@example.com")
    assert "already" in again.output
    me = signed_in(app, "member@example.com").get("/users/me").json()
    assert me["is_admin"] is True

    assert cli("revoke-admin", "member@example.com").exit_code == 0
    me = signed_in(app, "member@example.com").get("/users/me").json()
    assert me["is_admin"] is False
    assert cli("revoke-admin", "member@example.com").exit_code == 1


def test_grant_admin_needs_an_existing_user(cli):
    result = cli("grant-admin", "nobody@example.com")
    assert result.exit_code == 1
    assert "No user" in result.output
