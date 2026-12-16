from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlmodel import Session

from app.models.orders import Order, OrderStatus
from tests.conftest import USER_ID
from tests.test_order_management import OTHER_USER_ID, unexpected_request

START = datetime(2026, 12, 1, tzinfo=UTC)


def add_orders(engine, user_id, count, prefix="ord_"):
    with Session(engine) as session:
        for n in range(count):
            session.add(
                Order(
                    user_id=user_id,
                    duffel_order_id=f"{prefix}{n}",
                    booking_reference=f"REF{n:03}",
                    total_amount=Decimal("100.50") + n,
                    total_currency="AUD",
                    status=OrderStatus.CANCELLED if n == 0 else OrderStatus.CONFIRMED,
                    created_at=START + timedelta(days=n),
                )
            )
        session.commit()


def test_lists_own_orders_newest_first_without_calling_duffel(client_factory, engine):
    add_orders(engine, USER_ID, 3)
    add_orders(engine, OTHER_USER_ID, 2, prefix="ord_other")

    response = client_factory(unexpected_request).get("/orders")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [order["id"] for order in body["orders"]] == ["ord_2", "ord_1", "ord_0"]
    assert body["orders"][2]["status"] == "cancelled"
    assert body["orders"][0]["booking_reference"] == "REF002"
    assert Decimal(body["orders"][0]["total_amount"]) == Decimal("102.50")


def test_paginates_with_limit_and_offset(client_factory, engine):
    add_orders(engine, USER_ID, 5)

    body = client_factory(unexpected_request).get("/orders?limit=2&offset=2").json()

    assert body["total"] == 5
    assert [order["id"] for order in body["orders"]] == ["ord_2", "ord_1"]


def test_empty_list(client_factory):
    body = client_factory(unexpected_request).get("/orders").json()
    assert body == {"orders": [], "total": 0}


def test_rejects_bad_paging(client_factory):
    client = client_factory(unexpected_request)
    assert client.get("/orders?limit=0").status_code == 422
    assert client.get("/orders?limit=101").status_code == 422
    assert client.get("/orders?offset=-1").status_code == 422


def test_requires_login(client_factory):
    client = client_factory(unexpected_request, authenticated=False)
    assert client.get("/orders").status_code == 401
