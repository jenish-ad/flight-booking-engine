import json

import httpx
import pytest

AIRLINE = {"name": "Test Airways", "iata_code": "ZZ"}
PASSENGER = {
    "id": "pas_first",
    "title": "ms",
    "gender": "f",
    "given_name": "Jane",
    "family_name": "Doe",
    "born_on": "1990-05-15",
    "email": "jane.doe@example.com",
    "phone_number": "+61400000000",
}
ORDER = {
    "offer_id": "off_test",
    "passengers": [PASSENGER],
    "amount": "123.45",
    "currency": "AUD",
}


def airport(code):
    return {"name": code, "iata_code": code, "time_zone": "Australia/Sydney"}


def provider_order(**changes):
    order = {
        "id": "ord_test",
        "booking_reference": "ABC123",
        "total_amount": "123.45",
        "total_currency": "AUD",
        "created_at": "2026-10-05T09:00:00Z",
        "slices": [
            {
                "id": "sli_test",
                "segments": [
                    {
                        "id": "seg_test",
                        "origin": airport("SYD"),
                        "destination": airport("MEL"),
                        "departing_at": "2026-10-20T10:00:00",
                        "arriving_at": "2026-10-20T11:30:00",
                        "marketing_carrier": AIRLINE,
                        "operating_carrier": AIRLINE,
                        "marketing_carrier_flight_number": "123",
                        "stops": [],
                    }
                ],
            }
        ],
    }
    return {"data": order | changes}


def unexpected_request(request):
    raise AssertionError("Duffel should not be called")


def test_order_request_and_response(client_factory):
    def handler(request):
        assert request.method == "POST"
        assert str(request.url) == "https://duffel.test/air/orders"
        assert request.headers["Authorization"] == "Bearer duffel_test_placeholder"
        assert json.loads(request.content) == {
            "data": {
                "type": "instant",
                "selected_offers": ["off_test"],
                "passengers": [PASSENGER],
                "payments": [
                    {"type": "balance", "amount": "123.45", "currency": "AUD"}
                ],
            }
        }
        return httpx.Response(201, json=provider_order())

    response = client_factory(handler).post("/orders", json=ORDER)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == "ord_test"
    assert body["booking_reference"] == "ABC123"
    assert body["total_amount"] == "123.45"
    assert body["total_currency"] == "AUD"
    assert body["slices"][0]["stops"] == 0
    assert body["slices"][0]["segments"][0]["flight_number"] == "123"
    assert "duffel_test_placeholder" not in response.text


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "passenger_1"},
        {"title": "sir"},
        {"gender": "x"},
        {"given_name": "   "},
        {"born_on": "2999-01-01"},
        {"email": "not-an-email"},
        {"phone_number": "0412 345 678"},
    ],
)
def test_invalid_passenger_is_rejected(client_factory, changes):
    order = ORDER | {"passengers": [PASSENGER | changes]}
    response = client_factory(unexpected_request).post("/orders", json=order)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "changes",
    [
        {"offer_id": "offer_1"},
        {"passengers": []},
        {"passengers": [PASSENGER, PASSENGER]},
        {"amount": "-1"},
        {"currency": "AU"},
    ],
)
def test_invalid_order_is_rejected(client_factory, changes):
    response = client_factory(unexpected_request).post("/orders", json=ORDER | changes)
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("provider_status", "expected_status"),
    [(400, 422), (404, 409), (410, 409), (422, 422), (500, 502), (401, 503)],
)
def test_provider_errors_are_mapped(client_factory, provider_status, expected_status):
    def handler(request):
        return httpx.Response(provider_status, json={"errors": [{"title": "secret"}]})

    response = client_factory(handler).post("/orders", json=ORDER)
    assert response.status_code == expected_status
    assert "secret" not in response.text


def test_invalid_provider_response(client_factory):
    def handler(request):
        return httpx.Response(201, json={"data": {"id": "ord_test"}})

    response = client_factory(handler).post("/orders", json=ORDER)
    assert response.status_code == 502


def rejection(status, **error):
    return lambda request: httpx.Response(
        status, json={"errors": [error | {"title": "secret", "message": "Jane secret"}]}
    )


@pytest.mark.parametrize(
    ("error", "status", "message"),
    [
        ({"code": "offer_no_longer_available"}, 409, "no longer available"),
        ({"code": "offer_request_already_booked"}, 409, "already been booked"),
        ({"code": "price_changed"}, 409, "price has changed"),
        (
            {"code": "invalid", "source": {"pointer": "/passengers/0/born_on"}},
            422,
            "traveller 1's date of birth",
        ),
        (
            {"code": "invalid", "source": {"field": "data.passengers.1.phone_number"}},
            422,
            "traveller 2's mobile number",
        ),
        ({"code": "something_else"}, 422, "Check the traveller details"),
        # Duffel sometimes sends `source` as a plain string.
        (
            {"code": "invalid", "source": "passengers.0.email"},
            422,
            "traveller 1's email",
        ),
        ({"code": "invalid", "source": None}, 422, "Check the traveller details"),
    ],
)
def test_order_rejections_explain_what_to_fix(client_factory, error, status, message):
    response = client_factory(rejection(422, **error)).post("/orders", json=ORDER)
    assert response.status_code == status
    assert message in response.json()["detail"]
    # Duffel's own text can echo passenger data and is never passed on.
    assert "secret" not in response.text


def test_order_rejection_without_json_body(client_factory):
    response = client_factory(lambda request: httpx.Response(422, text="oops")).post(
        "/orders", json=ORDER
    )
    assert response.status_code == 422


def test_order_lists_passenger_types_without_personal_details(client_factory):
    passengers = [
        {
            "id": "pas_1",
            "type": "adult",
            "given_name": "Jane",
            "email": "jane@example.com",
        },
        {"id": "pas_2", "type": "child", "given_name": "Sam", "born_on": "2019-01-01"},
    ]

    def handler(request):
        return httpx.Response(201, json=provider_order(passengers=passengers))

    response = client_factory(handler).post("/orders", json=ORDER)
    assert response.status_code == 201
    assert response.json()["passengers"] == [
        {"id": "pas_1", "type": "adult", "age": None},
        {"id": "pas_2", "type": "child", "age": None},
    ]
    assert "Jane" not in response.text


def test_live_token_cannot_create_orders(client_factory):
    def handler(request):
        raise AssertionError("Duffel must not be called with a live token")

    client = client_factory(handler, token="duffel_live_secret")
    response = client.post("/orders", json=ORDER)

    assert response.status_code == 503
    assert "ALLOW_LIVE_DUFFEL" in response.json()["detail"]
    assert "duffel_live_secret" not in response.text


def test_live_token_allowed_when_opted_in(client_factory, monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_DUFFEL", "true")
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(500)

    client_factory(handler, token="duffel_live_secret").post("/orders", json=ORDER)

    assert seen, "opting in should let the order reach Duffel"
