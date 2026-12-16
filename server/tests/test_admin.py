from datetime import UTC, datetime, timedelta
from decimal import Decimal

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.api.deps import get_duffel_service
from app.api.routes import admin, users
from app.core.config import get_settings
from app.core.db import get_session
from app.core.roles import Perm
from app.crud.permissions import add_user_to_group, ensure_group
from app.crud.users import get_user_by_email
from app.models.orders import Order, OrderStatus
from app.services.duffel import DuffelService
from tests.test_flight_order import provider_order
from tests.test_roles import sign_up, signed_in

START = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture
def duffel_routes():
    """Responses the mock Duffel gives, keyed by "METHOD /path"; tests fill it in."""
    return {}


@pytest.fixture
def app(engine, duffel_routes):
    app = FastAPI()
    app.include_router(users.router)
    app.include_router(admin.router)

    def session():
        with Session(engine) as session:
            yield session

    def handler(request):
        key = f"{request.method} {request.url.path}"
        if key not in duffel_routes:
            raise AssertionError(f"Unexpected Duffel call: {key}")
        return duffel_routes[key]

    async def service():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            yield DuffelService(get_settings(), client)

    app.dependency_overrides[get_session] = session
    app.dependency_overrides[get_duffel_service] = service
    return app


@pytest.fixture
def boss(app, engine):
    sign_up(engine, "boss@example.com", admin=True)
    return signed_in(app, "boss@example.com")


def add_order(engine, email, n, *, amount="100", currency="USD", cancelled=False):
    with Session(engine) as db:
        user = get_user_by_email(db, email)
        db.add(
            Order(
                user_id=user.id,
                duffel_order_id=f"ord_{n}",
                booking_reference=f"REF{n:03}",
                total_amount=Decimal(amount),
                total_currency=currency,
                status=OrderStatus.CANCELLED if cancelled else OrderStatus.CONFIRMED,
                created_at=START + timedelta(days=n),
            )
        )
        db.commit()


@pytest.mark.parametrize(
    "path", ["/admin/stats", "/admin/orders", "/admin/orders/ord_1"]
)
def test_regular_users_are_refused(app, engine, path):
    sign_up(engine, "plain@example.com")
    assert signed_in(app, "plain@example.com").get(path).status_code == 403
    assert TestClient(app).get(path).status_code == 401


def test_dashboard_access_alone_does_not_show_orders(app, engine):
    """A role can see the overview without being allowed to read customers' orders."""
    sign_up(engine, "viewer@example.com")
    with Session(engine) as db:
        group = ensure_group(db, "Viewers", "", {Perm.VIEW_DASHBOARD: ""})
        add_user_to_group(db, get_user_by_email(db, "viewer@example.com"), group)
        db.commit()
    client = signed_in(app, "viewer@example.com")

    assert client.get("/admin/stats").status_code == 200
    assert client.get("/admin/orders").status_code == 403


def test_stats(boss, engine):
    sign_up(engine, "c@example.com")
    add_order(engine, "c@example.com", 1, amount="100.50", currency="USD")
    add_order(engine, "c@example.com", 2, amount="49.50", currency="USD")
    add_order(engine, "c@example.com", 3, amount="900", currency="NPR")
    add_order(engine, "c@example.com", 4, amount="500", cancelled=True)

    body = boss.get("/admin/stats").json()

    assert body["users"] == 2
    assert body["orders"] == 4
    assert body["confirmed_orders"] == 3
    assert body["cancelled_orders"] == 1
    # Per currency, sorted, and the cancelled order isn't counted.
    assert [(v["currency"], Decimal(v["amount"])) for v in body["booked_value"]] == [
        ("NPR", Decimal(900)),
        ("USD", Decimal(150)),
    ]


def test_stats_with_no_orders(boss):
    body = boss.get("/admin/stats").json()
    assert body["orders"] == 0
    assert body["booked_value"] == []


def test_orders_lists_everyones_newest_first(boss, engine):
    sign_up(engine, "a@example.com")
    sign_up(engine, "b@example.com")
    add_order(engine, "a@example.com", 1)
    add_order(engine, "b@example.com", 2)

    body = boss.get("/admin/orders").json()

    assert body["total"] == 2
    assert [(o["id"], o["user_email"]) for o in body["orders"]] == [
        ("ord_2", "b@example.com"),
        ("ord_1", "a@example.com"),
    ]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"q": "ref002"}, ["ord_2"]),
        ({"q": "ORD_3"}, ["ord_3"]),
        ({"q": "anna@"}, ["ord_3"]),
        ({"status": "cancelled"}, ["ord_2"]),
        ({"status": "confirmed", "q": "ann"}, ["ord_3", "ord_1"]),
        ({"limit": 1, "offset": 1}, ["ord_2"]),
    ],
)
def test_orders_search_filter_and_pages(boss, engine, params, expected):
    sign_up(engine, "ann@example.com")
    sign_up(engine, "anna@example.com")
    add_order(engine, "ann@example.com", 1)
    add_order(engine, "ann@example.com", 2, cancelled=True)
    add_order(engine, "anna@example.com", 3)

    body = boss.get("/admin/orders", params=params).json()

    assert [o["id"] for o in body["orders"]] == expected


def test_orders_rejects_an_unknown_status(boss):
    assert boss.get("/admin/orders", params={"status": "lost"}).status_code == 422


def test_order_detail_includes_the_live_itinerary(boss, engine, duffel_routes):
    sign_up(engine, "c@example.com")
    add_order(engine, "c@example.com", 1)
    duffel_routes["GET /air/orders/ord_1"] = httpx.Response(
        200, json=provider_order(id="ord_1")
    )

    body = boss.get("/admin/orders/ord_1").json()

    assert body["summary"]["user_email"] == "c@example.com"
    assert body["summary"]["booking_reference"] == "REF001"
    assert body["order"]["id"] == "ord_1"
    assert body["duffel_error"] is None


def test_order_detail_survives_duffel_failing(boss, engine, duffel_routes):
    sign_up(engine, "c@example.com")
    add_order(engine, "c@example.com", 1)
    duffel_routes["GET /air/orders/ord_1"] = httpx.Response(500)

    response = boss.get("/admin/orders/ord_1")

    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["id"] == "ord_1"
    assert body["order"] is None
    assert "Duffel" in body["duffel_error"]


def test_order_detail_not_in_our_table_is_404_without_asking_duffel(boss):
    # duffel_routes is empty, so any Duffel call would fail the test.
    assert boss.get("/admin/orders/ord_unknown").status_code == 404


def test_order_detail_rejects_a_malformed_id(boss):
    assert boss.get("/admin/orders/not-an-order").status_code == 422
