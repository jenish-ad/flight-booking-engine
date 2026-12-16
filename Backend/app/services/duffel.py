import re
from decimal import Decimal

import httpx

from app.core.config import Settings
from app.schemas.booking import CreateOrderRequest, OrderCancellation, OrderResponse
from app.schemas.flight import (
    FlightOffer,
    FlightSearchRequest,
    FlightSearchResponse,
    PricedOffer,
)
from app.schemas.places import Place, PlaceSearchResponse
from app.schemas.seat_map import SeatMap, SeatMapsResponse
from app.utils.log_manager import get_app_logger

logger = get_app_logger(__name__)

# Traveller fields Duffel can reject, in words we can show the customer.
PASSENGER_FIELDS = {
    "title": "title",
    "gender": "gender",
    "given_name": "first name",
    "family_name": "last name",
    "born_on": "date of birth",
    "email": "email",
    "phone_number": "mobile number",
    "identity_documents": "passport details",
}

OFFER_GONE = (
    409,
    "The airline says this fare is no longer available. Please search again and choose another flight.",
)
PRICE_CHANGED = (
    409,
    "The price has changed since it was confirmed. Please confirm the price again.",
)
ALREADY_BOOKED = (
    409,
    "This offer has already been booked. Search again for a new fare.",
)
# Duffel error codes (https://duffel.com/docs/api/overview/errors) mapped to
# (HTTP status for our client, message the customer can act on).
DUFFEL_ERROR_MESSAGES: dict[str, tuple[int, str]] = {
    "offer_no_longer_available": OFFER_GONE,
    "offer_expired": OFFER_GONE,
    "not_found": OFFER_GONE,
    "price_changed": PRICE_CHANGED,
    "payment_amount_does_not_match_order_amount": PRICE_CHANGED,
    "payment_currency_does_not_match_order_currency": PRICE_CHANGED,
    "offer_request_already_booked": ALREADY_BOOKED,
    "order_creation_already_attempted": ALREADY_BOOKED,
    "duplicate_booking": (
        409,
        "The airline already has this booking for these travellers. Check My trips before booking again.",
    ),
    "ancillary_service_not_available": (
        409,
        "A selected seat or extra is no longer available. Please choose your seats again.",
    ),
    "duplicate_passenger_names": (
        422,
        "Two travellers have the same name. Each traveller needs their own name.",
    ),
    "invalid_passenger_name": (
        422,
        "The airline didn't accept a traveller's name. Use letters only, as on the passport.",
    ),
    "invalid_passenger_title": (422, "The airline didn't accept a traveller's title."),
    "invalid_phone_number": (
        422,
        "The airline didn't accept a mobile number. Use international format, e.g. +61400000000.",
    ),
    "invalid_email_address": (
        422,
        "The airline didn't accept an email address. Check it and try again.",
    ),
    "order_passengers_incompatible_with_offer": (
        422,
        "The travellers don't match the fare that was searched. Please search again.",
    ),
    "insufficient_balance": (
        503,
        "Booking is temporarily unavailable. Please try again later.",
    ),
}


def _provider_errors(response: httpx.Response) -> list[dict]:
    try:
        errors = response.json().get("errors")
    except (ValueError, AttributeError):
        return []
    return (
        [error for error in errors if isinstance(error, dict)]
        if isinstance(errors, list)
        else []
    )


def _error_location(error: dict) -> str:
    """Where Duffel says the problem is: `source` is usually {"pointer", "field"} but can be a plain string."""
    source = error.get("source")
    if isinstance(source, dict):
        return str(source.get("pointer") or source.get("field") or "")
    return str(source or "")


def parse_duffel_error(errors: list[dict]) -> "DuffelError | None":
    """Map the first Duffel error code we recognise to a customer-facing error.

    Unlike a generic "title: message" fallback, Duffel's free text is never
    returned: it can echo passenger details. None means no code was recognised.
    """
    for error in errors:
        known = DUFFEL_ERROR_MESSAGES.get(str(error.get("code", "")))
        if known is not None:
            return DuffelError(*known)
    return None


def _order_rejection(response: httpx.Response) -> "DuffelError":
    """Turn Duffel's refusal to create an order into a message the customer can act on.

    Only Duffel's error codes and field names are read, never its free-text
    messages, which can echo the passenger details that were sent.
    """
    errors = _provider_errors(response)
    codes = {str(error.get("code", "")) for error in errors}
    logger.warning(
        "Duffel rejected an order: status=%s codes=%s fields=%s",
        response.status_code,
        sorted(codes),
        [_error_location(error) for error in errors],
    )

    # The airline itself refused the seats. Re-pricing doesn't help: Duffel can
    # still price an offer the airline won't sell, so send them to search again.
    if response.status_code in (404, 410):
        return DuffelError(*OFFER_GONE)
    mapped = parse_duffel_error(errors)
    if mapped is not None:
        return mapped
    for error in errors:
        # e.g. "/passengers/1/born_on" or "data.passengers.1.born_on"
        match = re.search(r"passengers[/.](\d+)[/.](\w+)", _error_location(error))
        if match and match.group(2) in PASSENGER_FIELDS:
            number = int(match.group(1)) + 1
            return DuffelError(
                422,
                f"The airline didn't accept traveller {number}'s "
                f"{PASSENGER_FIELDS[match.group(2)]}. Check it and try again.",
            )
    return DuffelError(
        422,
        "The airline couldn't accept this booking. Check the traveller details and try again.",
    )


class DuffelError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class DuffelService:
    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """Send a request to Duffel and map transport/auth/rate-limit failures.

        Endpoint-specific 4xx handling is left to the caller.
        """
        token = self.settings.duffel_access_token.get_secret_value().strip()
        if not token:
            raise DuffelError(
                503, "Flights are not configured: DUFFEL_ACCESS_TOKEN is missing."
            )
        try:
            response = await self.client.request(
                method,
                f"{str(self.settings.duffel_base_url).rstrip('/')}{path}",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Duffel-Version": "v2",
                    "Accept": "application/json",
                    "Accept-Encoding": "gzip",
                },
                timeout=httpx.Timeout(30.0, connect=10.0),
                follow_redirects=False,
                **kwargs,
            )
        except httpx.TimeoutException:
            raise DuffelError(504, "Duffel timed out. Please try again.") from None
        except httpx.RequestError:
            raise DuffelError(
                502, "Unable to reach Duffel. Please try again later."
            ) from None

        # Do not forward raw provider errors: they may include sensitive request data.
        if response.status_code in (401, 403):
            raise DuffelError(
                503,
                "Duffel authentication failed. Check the server's access token and permissions.",
            )
        if response.status_code == 429:
            raise DuffelError(429, "Duffel rate limit reached. Please try again later.")
        return response

    async def search(self, search: FlightSearchRequest) -> FlightSearchResponse:
        slices = [
            {
                "origin": search.origin,
                "destination": search.destination,
                "departure_date": search.departure_date.isoformat(),
            }
        ]
        if search.return_date is not None:
            # A round trip is a second slice flying back the other way.
            slices.append(
                {
                    "origin": search.destination,
                    "destination": search.origin,
                    "departure_date": search.return_date.isoformat(),
                }
            )
        # Duffel takes adults by type and anyone under 18 by age, never both.
        passengers = [{"type": "adult"} for _ in range(search.adults)]
        passengers += [{"age": age} for age in search.child_ages]
        payload = {
            "data": {
                "slices": slices,
                "passengers": passengers,
                "cabin_class": search.cabin_class,
            }
        }
        response = await self._request(
            "POST",
            "/air/offer_requests",
            params={"return_offers": "true"},
            json=payload,
        )
        if response.status_code in (400, 422):
            raise DuffelError(
                422,
                "Duffel rejected the search. Check the airport codes, departure date, passengers and cabin class.",
            )
        if not response.is_success:
            raise DuffelError(
                502,
                "Duffel could not complete the flight search. Please try again later.",
            )

        try:
            data = response.json()["data"]
            return FlightSearchResponse(
                offer_request_id=data["id"],
                passengers=data["passengers"],
                offers=[self._normalize_offer(offer) for offer in data["offers"]],
            )
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid flight search response."
            ) from None

    async def search_places(self, query: str) -> PlaceSearchResponse:
        response = await self._request(
            "GET", "/places/suggestions", params={"query": query}
        )
        if response.status_code in (400, 422):
            raise DuffelError(422, "Duffel rejected the place search.")
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not search places. Please try again later."
            )

        try:
            # skip places with no iata code, we can't search flights with them
            return PlaceSearchResponse(
                places=[
                    self._normalize_place(place)
                    for place in response.json()["data"]
                    if place.get("iata_code")
                ]
            )
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid place search response."
            ) from None

    async def get_offer(self, offer_id: str) -> PricedOffer:
        """Fetch the latest version of an offer, re-checked with the airline."""
        response = await self._request("GET", f"/air/offers/{offer_id}")
        if response.status_code in (400, 404, 410, 422):
            raise DuffelError(
                410, "This offer is no longer available. Please search again."
            )
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not confirm the price. Please try again later."
            )

        try:
            offer = response.json()["data"]
            payment = offer.get("payment_requirements") or {}
            return PricedOffer(
                offer=self._normalize_offer(offer),
                requires_instant_payment=payment.get("requires_instant_payment", True),
                price_guaranteed_until=payment.get("price_guarantee_expires_at"),
                passenger_identity_documents_required=offer.get(
                    "passenger_identity_documents_required", False
                ),
            )
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid offer response."
            ) from None

    async def get_seat_maps(self, offer_id: str) -> SeatMapsResponse:
        response = await self._request(
            "GET", "/air/seat_maps", params={"offer_id": offer_id}
        )
        if response.status_code in (400, 404, 410, 422):
            raise DuffelError(
                410, "This offer is no longer available. Please search again."
            )
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not load the seat map. Please try again later."
            )

        try:
            return SeatMapsResponse(
                offer_id=offer_id,
                seat_maps=[
                    self._normalize_seat_map(seat_map)
                    for seat_map in response.json()["data"]
                ],
            )
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid seat map response."
            ) from None

    async def _seats_total(self, order: CreateOrderRequest) -> Decimal:
        """Check the selected seats against the live seat map and sum their prices.

        The client only sends seat ids, so it cannot change what a seat costs.
        """
        seat_maps = (await self.get_seat_maps(order.offer_id)).seat_maps
        available = {
            service.id: (seat_map.segment_id, service)
            for seat_map in seat_maps
            for cabin in seat_map.cabins
            for row in cabin.rows
            for section in row.sections
            for element in section
            for service in element.available_services
        }
        passenger_ids = {passenger.id for passenger in order.passengers}
        booked = set()
        total = Decimal(0)
        for service_id in order.services:
            if service_id not in available:
                raise DuffelError(
                    409,
                    "A selected seat is no longer available. Please reload the seat map.",
                )
            segment_id, service = available[service_id]
            if service.passenger_id not in passenger_ids:
                raise DuffelError(
                    422, "A selected seat is for a passenger who is not on this order."
                )
            if (service.passenger_id, segment_id) in booked:
                raise DuffelError(
                    422, "Each passenger can select only one seat per flight."
                )
            if service.total_currency != order.currency:
                raise DuffelError(
                    409, "Seat prices are in a different currency from the flight."
                )
            booked.add((service.passenger_id, segment_id))
            total += service.total_amount
        return total

    def ensure_booking_enabled(self) -> None:
        # Orders are paid from the Duffel balance: free in test mode, real money live.
        if self.settings.duffel_live_token and not self.settings.allow_live_duffel:
            raise DuffelError(
                503,
                "Booking is disabled: the server has a live Duffel token. "
                "Use a duffel_test_ token, or set ALLOW_LIVE_DUFFEL=true.",
            )

    async def order_total(self, order: CreateOrderRequest) -> Decimal:
        """The fare sent by the client plus the live price of the selected seats."""
        amount = order.amount
        if order.services:
            amount += await self._seats_total(order)
        return amount

    async def create_order(self, order: CreateOrderRequest) -> OrderResponse:
        self.ensure_booking_enabled()
        amount = await self.order_total(order)

        payload = {
            "data": {
                "type": "instant",
                "selected_offers": [order.offer_id],
                "passengers": [
                    passenger.model_dump(mode="json") for passenger in order.passengers
                ],
                "payments": [
                    {
                        "type": "balance",
                        "amount": str(amount),
                        "currency": order.currency,
                    }
                ],
            }
        }
        if order.services:
            payload["data"]["services"] = [
                {"id": service_id, "quantity": 1} for service_id in order.services
            ]
        response = await self._request("POST", "/air/orders", json=payload)
        if response.status_code in (400, 404, 410, 422):
            raise _order_rejection(response)
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not create the order. Please try again later."
            )

        return self._parse_order(response)

    async def get_order(self, order_id: str) -> OrderResponse:
        response = await self._request("GET", f"/air/orders/{order_id}")
        if response.status_code == 404:
            raise DuffelError(404, "Order not found.")
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not load the order. Please try again later."
            )
        return self._parse_order(response)

    async def create_cancellation(self, order_id: str) -> OrderCancellation:
        """Ask Duffel for a cancellation quote. Nothing is cancelled until it is confirmed."""
        response = await self._request(
            "POST", "/air/order_cancellations", json={"data": {"order_id": order_id}}
        )
        if response.status_code in (400, 404, 409, 422):
            raise DuffelError(409, "This order cannot be cancelled.")
        if not response.is_success:
            raise DuffelError(
                502, "Duffel could not start the cancellation. Please try again later."
            )
        return self._parse_cancellation(response)

    async def confirm_cancellation(self, cancellation_id: str) -> OrderCancellation:
        response = await self._request(
            "POST", f"/air/order_cancellations/{cancellation_id}/actions/confirm"
        )
        if response.status_code in (400, 404, 409, 410, 422):
            raise DuffelError(
                409,
                "This cancellation quote has expired or was replaced. Please request a new one.",
            )
        if not response.is_success:
            raise DuffelError(
                502,
                "Duffel could not confirm the cancellation. Please try again later.",
            )
        return self._parse_cancellation(response)

    def _parse_order(self, response: httpx.Response) -> OrderResponse:
        try:
            data = response.json()["data"]
            return OrderResponse(
                id=data["id"],
                booking_reference=data["booking_reference"],
                total_amount=data["total_amount"],
                total_currency=data["total_currency"],
                created_at=data["created_at"],
                cancelled_at=data.get("cancelled_at"),
                slices=self._normalize_slices(data["slices"]),
                passengers=[
                    {"id": passenger["id"], "type": passenger.get("type")}
                    for passenger in data.get("passengers") or []
                ],
            )
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid order response."
            ) from None

    @staticmethod
    def _parse_cancellation(response: httpx.Response) -> OrderCancellation:
        try:
            data = response.json()["data"]
            return OrderCancellation(
                id=data["id"],
                order_id=data["order_id"],
                refund_amount=data.get("refund_amount"),
                refund_currency=data.get("refund_currency"),
                refund_to=data.get("refund_to"),
                expires_at=data["expires_at"],
                confirmed_at=data.get("confirmed_at"),
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            raise DuffelError(
                502, "Duffel returned an invalid cancellation response."
            ) from None

    @staticmethod
    def _normalize_slices(raw_slices: list[dict]) -> list[dict]:
        slices = []
        for flight_slice in raw_slices:
            segments = flight_slice["segments"]
            slices.append(
                {
                    "id": flight_slice["id"],
                    "origin": segments[0]["origin"],
                    "destination": segments[-1]["destination"],
                    "departing_at": segments[0]["departing_at"],
                    "arriving_at": segments[-1]["arriving_at"],
                    "stops": len(segments)
                    - 1
                    + sum(len(s.get("stops") or []) for s in segments),
                    "segments": [
                        {
                            "id": segment["id"],
                            "origin": segment["origin"],
                            "destination": segment["destination"],
                            "departing_at": segment["departing_at"],
                            "arriving_at": segment["arriving_at"],
                            "marketing_carrier": segment["marketing_carrier"],
                            "operating_carrier": segment["operating_carrier"],
                            "flight_number": segment["marketing_carrier_flight_number"],
                        }
                        for segment in segments
                    ],
                }
            )
        return slices

    @staticmethod
    def _normalize_place(place: dict) -> Place:
        def fields(p: dict) -> dict:
            return {
                "id": p["id"],
                "name": p["name"],
                "iata_code": p["iata_code"],
                "iata_city_code": p.get("iata_city_code"),
                "iata_country_code": p["iata_country_code"],
                "city_name": p.get("city_name"),
                "time_zone": p.get("time_zone"),
            }

        # duffel sometimes sends airports on airport results too, only keep them for cities
        airports = []
        if place["type"] == "city":
            airports = [
                fields(a) for a in place.get("airports") or [] if a.get("iata_code")
            ]

        return Place(**fields(place), type=place["type"], airports=airports)

    @staticmethod
    def _normalize_seat_map(seat_map: dict) -> SeatMap:
        return SeatMap(
            id=seat_map["id"],
            slice_id=seat_map["slice_id"],
            segment_id=seat_map["segment_id"],
            cabins=[
                {
                    "cabin_class": cabin["cabin_class"],
                    "deck": cabin["deck"],
                    "aisles": cabin["aisles"],
                    "wings": cabin.get("wings"),
                    "rows": [
                        {
                            "sections": [
                                [
                                    {
                                        "type": element["type"],
                                        "designator": element.get("designator"),
                                        "name": element.get("name"),
                                        "disclosures": element.get("disclosures") or [],
                                        "available_services": [
                                            {
                                                "id": service["id"],
                                                "passenger_id": service["passenger_id"],
                                                "total_amount": service["total_amount"],
                                                "total_currency": service[
                                                    "total_currency"
                                                ],
                                            }
                                            for service in element.get(
                                                "available_services"
                                            )
                                            or []
                                        ],
                                    }
                                    for element in section["elements"]
                                ]
                                for section in row["sections"]
                            ]
                        }
                        for row in cabin["rows"]
                    ],
                }
                for cabin in seat_map["cabins"]
            ],
        )

    @staticmethod
    def _normalize_offer(offer: dict) -> FlightOffer:
        return FlightOffer(
            id=offer["id"],
            airline=offer["owner"],
            total_amount=offer["total_amount"],
            total_currency=offer["total_currency"],
            expires_at=offer["expires_at"],
            passengers=offer["passengers"],
            slices=DuffelService._normalize_slices(offer["slices"]),
        )
