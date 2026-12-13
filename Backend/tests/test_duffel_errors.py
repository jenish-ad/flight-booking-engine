import pytest

from app.services.duffel import DUFFEL_ERROR_MESSAGES, parse_duffel_error


@pytest.mark.parametrize(
    ("code", "status", "message"),
    [
        ("offer_no_longer_available", 409, "search again"),
        ("offer_expired", 409, "search again"),
        ("price_changed", 409, "confirm the price again"),
        ("ancillary_service_not_available", 409, "choose your seats again"),
        ("duplicate_booking", 409, "already has this booking"),
        ("invalid_phone_number", 422, "+61400000000"),
    ],
)
def test_known_codes_map_to_customer_messages(code, status, message):
    error = parse_duffel_error([{"code": code, "message": "Jane Doe secret"}])

    assert error is not None
    assert error.status_code == status
    assert message in error.detail
    assert "secret" not in error.detail


def test_first_recognised_code_wins():
    error = parse_duffel_error(
        [
            {"code": "unknown_thing"},
            {"code": "price_changed"},
            {"code": "offer_expired"},
        ]
    )

    assert error.detail == DUFFEL_ERROR_MESSAGES["price_changed"][1]


@pytest.mark.parametrize(
    "errors",
    [[], [{"code": "unknown_thing"}], [{"title": "no code"}], [{"code": None}]],
)
def test_unrecognised_errors_return_none(errors):
    assert parse_duffel_error(errors) is None
