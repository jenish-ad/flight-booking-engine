import base64
import hashlib
import hmac
import json
import uuid
from decimal import Decimal

import httpx
import pytest
from sqlmodel import Session, select

from app.core.config import get_settings
from app.models.orders import Order
from app.models.payments import Payment, PaymentStatus
from app.services.esewa import EsewaService
from tests.test_flight_order import ORDER, provider_order
from tests.test_flight_price import provider_offer

# ORDER is 123.45 AUD; at 90 NPR per AUD that's 11110.50 NPR.
TOTAL_NPR = "11110.50"
OTHER_USER = uuid.UUID("00000000-0000-0000-0000-000000000002")


@pytest.fixture(autouse=True)
def npr_rates(monkeypatch):
    monkeypatch.setenv("NPR_RATES", "AUD=90")


def esewa():
    return EsewaService(get_settings(), None)


def callback(transaction_uuid, total_amount=TOTAL_NPR, status="COMPLETE", **changes):
    """The base64 `data` eSewa puts on success_url, signed like eSewa signs it."""
    values = {
        "transaction_code": "000AWEO",
        "status": status,
        "total_amount": total_amount,
        "transaction_uuid": transaction_uuid,
        "product_code": "EPAYTEST",
        "signed_field_names": (
            "transaction_code,status,total_amount,transaction_uuid,"
            "product_code,signed_field_names"
        ),
    }
    values["signature"] = esewa().sign(values, values["signed_field_names"].split(","))
    values |= changes
    return base64.b64encode(json.dumps(values).encode()).decode()


class Provider:
    """Answers Duffel and eSewa requests, and records what was asked."""

    def __init__(self, esewa_status="COMPLETE", order_status=201):
        self.esewa_status = esewa_status
        self.order_status = order_status
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        if request.url.host == "rc.esewa.com.np":
            return httpx.Response(
                200,
                json={
                    "product_code": "EPAYTEST",
                    "transaction_uuid": request.url.params["transaction_uuid"],
                    "total_amount": float(request.url.params["total_amount"]),
                    "status": self.esewa_status,
                    "ref_id": "000AWEO",
                },
            )
        if request.method == "GET" and request.url.path == "/air/offers/off_test":
            return httpx.Response(200, json=provider_offer())
        if request.method == "POST" and request.url.path == "/air/orders":
            if self.order_status != 201:
                return httpx.Response(self.order_status, json={"errors": []})
            return httpx.Response(201, json=provider_order())
        raise AssertionError(f"Unexpected request {request.method} {request.url}")

    def count(self, path):
        return sum(request.url.path == path for request in self.requests)


def start(client):
    response = client.post("/payments/esewa", json=ORDER)
    assert response.status_code == 201, response.text
    return response.json()


def stored_payment(engine):
    with Session(engine) as session:
        return session.exec(select(Payment)).one()


def test_signature_is_base64_hmac_sha256_of_ordered_fields():
    values = {
        "total_amount": "100",
        "transaction_uuid": "11-201-13",
        "product_code": "EPAYTEST",
    }
    message = b"total_amount=100,transaction_uuid=11-201-13,product_code=EPAYTEST"
    expected = base64.b64encode(
        hmac.new(b"8gBm/:&EnhH.1/q", message, hashlib.sha256).digest()
    ).decode()
    assert (
        esewa().sign(values, ["total_amount", "transaction_uuid", "product_code"])
        == expected
    )


def test_start_returns_signed_form_priced_in_npr(client_factory, engine):
    provider = Provider()
    form = start(client_factory(provider))

    fields = form["fields"]
    assert form["action_url"] == "https://rc-epay.esewa.com.np/api/epay/main/v2/form"
    assert fields["total_amount"] == fields["amount"] == TOTAL_NPR
    assert fields["product_code"] == "EPAYTEST"
    assert fields["transaction_uuid"] == form["transaction_uuid"]
    assert fields["success_url"] == "http://localhost:3000/booking/esewa/success"
    assert fields["failure_url"] == (
        "http://localhost:3000/booking/esewa/failure"
        f"?transaction_uuid={form['transaction_uuid']}"
    )
    assert fields["signature"] == esewa().sign(
        fields, fields["signed_field_names"].split(",")
    )

    payment = stored_payment(engine)
    assert payment.status == PaymentStatus.PENDING
    assert payment.total_amount == Decimal(TOTAL_NPR)
    assert payment.booking_request["passengers"] == ORDER["passengers"]
    # Nothing is booked until eSewa confirms the payment.
    assert provider.count("/air/orders") == 0


def test_start_rejects_currency_without_a_rate(client_factory):
    provider = Provider()
    response = client_factory(provider).post(
        "/payments/esewa", json=ORDER | {"currency": "JPY"}
    )
    assert response.status_code == 422
    assert "JPY" in response.json()["detail"]
    assert provider.requests == []


def test_start_rejects_a_changed_price(client_factory, engine):
    response = client_factory(Provider()).post(
        "/payments/esewa", json=ORDER | {"amount": "100.00"}
    )
    assert response.status_code == 409
    with Session(engine) as session:
        assert session.exec(select(Payment)).all() == []


def test_verify_books_the_flight_once(client_factory, engine):
    provider = Provider()
    client = client_factory(provider)
    form = start(client)

    data = callback(form["transaction_uuid"])
    response = client.post("/payments/esewa/verify", json={"data": data})
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "complete",
        "offer_id": "off_test",
        "order_id": "ord_test",
    }

    payment = stored_payment(engine)
    assert payment.provider_ref == "000AWEO"
    assert payment.duffel_order_id == "ord_test"
    assert payment.booking_request is None
    with Session(engine) as session:
        assert session.exec(select(Order)).one().duffel_order_id == "ord_test"

    # A reload of the success page returns the same order without booking again.
    again = client.post("/payments/esewa/verify", json={"data": data})
    assert again.json()["order_id"] == "ord_test"
    assert provider.count("/air/orders") == 1


def test_verify_accepts_amount_formatted_with_commas(client_factory):
    client = client_factory(Provider())
    form = start(client)
    data = callback(form["transaction_uuid"], total_amount="11,110.5")
    response = client.post("/payments/esewa/verify", json={"data": data})
    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "data",
    [
        "not base64 json",
        base64.b64encode(b'{"status": "COMPLETE"}').decode(),
    ],
)
def test_verify_rejects_unreadable_data(client_factory, data):
    response = client_factory(Provider()).post(
        "/payments/esewa/verify", json={"data": data}
    )
    assert response.status_code == 400


def test_verify_rejects_a_forged_signature(client_factory, engine):
    provider = Provider()
    client = client_factory(provider)
    form = start(client)

    data = callback(form["transaction_uuid"], signature="Zm9yZ2Vk")
    response = client.post("/payments/esewa/verify", json={"data": data})
    assert response.status_code == 400
    assert stored_payment(engine).status == PaymentStatus.PENDING
    assert provider.count("/air/orders") == 0


def test_verify_rejects_a_different_amount(client_factory, engine):
    provider = Provider()
    client = client_factory(provider)
    form = start(client)

    data = callback(form["transaction_uuid"], total_amount="10.00")
    response = client.post("/payments/esewa/verify", json={"data": data})
    assert response.status_code == 400
    assert provider.count("/air/orders") == 0


def test_verify_needs_esewa_status_api_to_agree(client_factory, engine):
    provider = Provider(esewa_status="PENDING")
    client = client_factory(provider)
    form = start(client)

    response = client.post(
        "/payments/esewa/verify", json={"data": callback(form["transaction_uuid"])}
    )
    assert response.status_code == 409
    assert stored_payment(engine).status == PaymentStatus.PENDING
    assert provider.count("/air/orders") == 0


def test_verify_hides_other_users_payments(client_factory):
    form = start(client_factory(Provider()))
    other = client_factory(Provider(), user_id=OTHER_USER)
    response = other.post(
        "/payments/esewa/verify", json={"data": callback(form["transaction_uuid"])}
    )
    assert response.status_code == 404


def test_verify_records_paid_but_unbooked(client_factory, engine):
    client = client_factory(Provider(order_status=500))
    form = start(client)

    response = client.post(
        "/payments/esewa/verify", json={"data": callback(form["transaction_uuid"])}
    )
    assert response.status_code == 502
    assert "000AWEO" in response.json()["detail"]
    payment = stored_payment(engine)
    assert payment.status == PaymentStatus.BOOKING_FAILED
    assert payment.failure_reason


def test_cancel_marks_unpaid_payment_failed(client_factory, engine):
    client = client_factory(Provider(esewa_status="NOT_FOUND"))
    form = start(client)

    response = client.post(f"/payments/esewa/{form['transaction_uuid']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert stored_payment(engine).status == PaymentStatus.FAILED


def test_cancel_keeps_a_payment_esewa_completed(client_factory, engine):
    client = client_factory(Provider(esewa_status="COMPLETE"))
    form = start(client)

    response = client.post(f"/payments/esewa/{form['transaction_uuid']}/cancel")
    assert response.status_code == 409
    assert stored_payment(engine).status == PaymentStatus.PENDING


def test_payment_endpoints_need_sign_in(client_factory):
    client = client_factory(Provider(), authenticated=False)
    assert client.post("/payments/esewa", json=ORDER).status_code == 401
    assert client.post("/payments/esewa/verify", json={"data": "x"}).status_code == 401
