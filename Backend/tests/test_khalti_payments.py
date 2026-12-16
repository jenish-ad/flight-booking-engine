import json
import uuid

import httpx
import pytest
from sqlmodel import Session, select

from app.models.orders import Order
from app.models.payments import Payment, PaymentProvider, PaymentStatus
from tests.test_flight_order import ORDER, provider_order
from tests.test_flight_price import provider_offer

# ORDER is 123.45 AUD; at 90 NPR per AUD that's Rs 11110.50, or 1111050 paisa.
TOTAL_PAISA = 1111050
PIDX = "bZQLD9wRVWo4CdESSfuSsB"
OTHER_USER = uuid.UUID("00000000-0000-0000-0000-000000000002")


@pytest.fixture(autouse=True)
def khalti_settings(monkeypatch):
    monkeypatch.setenv("NPR_RATES", "AUD=90")
    monkeypatch.setenv("KHALTI_SECRET_KEY", "test_secret_key")


class Provider:
    """Answers Duffel and Khalti requests, and records what was asked."""

    def __init__(self, status="Completed", total_amount=TOTAL_PAISA, initiate=200):
        self.status = status
        self.total_amount = total_amount
        self.initiate_status = initiate
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        if request.url.host == "dev.khalti.com":
            assert request.headers["Authorization"] == "Key test_secret_key"
            if request.url.path == "/api/v2/epayment/initiate/":
                if self.initiate_status != 200:
                    return httpx.Response(self.initiate_status, json={})
                return httpx.Response(
                    200,
                    json={
                        "pidx": PIDX,
                        "payment_url": f"https://test-pay.khalti.com/?pidx={PIDX}",
                        "expires_at": "2026-12-16T16:26:16.471649+05:45",
                        "expires_in": 1800,
                    },
                )
            if request.url.path == "/api/v2/epayment/lookup/":
                assert json.loads(request.content) == {"pidx": PIDX}
                completed = self.status == "Completed"
                return httpx.Response(
                    400 if self.status in ("User canceled", "Expired") else 200,
                    json={
                        "pidx": PIDX,
                        "total_amount": self.total_amount,
                        "status": self.status,
                        "transaction_id": "GFq9PFS7b2iYvL8Lir9oXe"
                        if completed
                        else None,
                        "fee": 0,
                        "refunded": False,
                    },
                )
        if request.method == "GET" and request.url.path == "/air/offers/off_test":
            return httpx.Response(200, json=provider_offer())
        if request.method == "POST" and request.url.path == "/air/orders":
            return httpx.Response(201, json=provider_order())
        raise AssertionError(f"Unexpected request {request.method} {request.url}")

    def count(self, path):
        return sum(request.url.path == path for request in self.requests)


def start(client):
    response = client.post("/payments/khalti", json=ORDER)
    assert response.status_code == 201, response.text
    return response.json()


def stored_payment(engine):
    with Session(engine) as session:
        return session.exec(select(Payment)).one()


def verify(client, pidx=PIDX):
    return client.post("/payments/khalti/verify", json={"pidx": pidx})


def test_start_opens_a_khalti_session_in_paisa(client_factory, engine):
    provider = Provider()
    started = start(client_factory(provider))

    assert started["payment_url"] == f"https://test-pay.khalti.com/?pidx={PIDX}"
    initiate = next(r for r in provider.requests if r.url.host == "dev.khalti.com")
    assert json.loads(initiate.content) == {
        "return_url": "http://localhost:3000/booking/khalti/return",
        "website_url": "http://localhost:3000",
        "amount": TOTAL_PAISA,
        "purchase_order_id": started["transaction_uuid"],
        "purchase_order_name": "Flight booking",
    }

    payment = stored_payment(engine)
    assert payment.provider == PaymentProvider.KHALTI
    assert payment.provider_token == PIDX
    assert payment.status == PaymentStatus.PENDING
    assert provider.count("/air/orders") == 0


def test_start_needs_a_secret_key(client_factory, monkeypatch):
    monkeypatch.setenv("KHALTI_SECRET_KEY", "")
    provider = Provider()
    response = client_factory(provider).post("/payments/khalti", json=ORDER)
    assert response.status_code == 503
    assert provider.requests == []


def test_start_records_a_session_khalti_refused(client_factory, engine):
    response = client_factory(Provider(initiate=400)).post(
        "/payments/khalti", json=ORDER
    )
    assert response.status_code == 502
    assert stored_payment(engine).status == PaymentStatus.FAILED


def test_verify_books_the_flight_once(client_factory, engine):
    provider = Provider()
    client = client_factory(provider)
    start(client)

    response = verify(client)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "complete",
        "offer_id": "off_test",
        "order_id": "ord_test",
    }
    payment = stored_payment(engine)
    assert payment.provider_ref == "GFq9PFS7b2iYvL8Lir9oXe"
    assert payment.booking_request is None
    with Session(engine) as session:
        assert session.exec(select(Order)).one().duffel_order_id == "ord_test"

    assert verify(client).json()["order_id"] == "ord_test"
    assert provider.count("/air/orders") == 1
    assert provider.count("/api/v2/epayment/lookup/") == 1


@pytest.mark.parametrize("status", ["User canceled", "Expired"])
def test_verify_marks_cancelled_payments_failed(client_factory, engine, status):
    provider = Provider(status=status)
    client = client_factory(provider)
    start(client)

    response = verify(client)
    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert stored_payment(engine).status == PaymentStatus.FAILED
    assert provider.count("/air/orders") == 0


@pytest.mark.parametrize("status", ["Pending", "Initiated", "Refunded"])
def test_verify_holds_unfinished_payments(client_factory, engine, status):
    provider = Provider(status=status)
    client = client_factory(provider)
    start(client)

    response = verify(client)
    assert response.status_code == 409
    assert status in response.json()["detail"]
    assert stored_payment(engine).status == PaymentStatus.PENDING
    assert provider.count("/air/orders") == 0


def test_verify_rejects_a_different_amount(client_factory, engine):
    provider = Provider(total_amount=1000)
    client = client_factory(provider)
    start(client)

    assert verify(client).status_code == 400
    assert provider.count("/air/orders") == 0


def test_verify_hides_other_users_payments(client_factory):
    start(client_factory(Provider()))
    other = client_factory(Provider(), user_id=OTHER_USER)
    assert verify(other).status_code == 404


def test_verify_unknown_pidx(client_factory):
    assert verify(client_factory(Provider()), pidx="unknownPidx").status_code == 404


def test_khalti_endpoints_need_sign_in(client_factory):
    client = client_factory(Provider(), authenticated=False)
    assert client.post("/payments/khalti", json=ORDER).status_code == 401
    assert verify(client).status_code == 401
