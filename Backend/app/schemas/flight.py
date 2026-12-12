from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

AirportCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$"),
]

CurrencyCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$"),
]

OfferId = Annotated[str, StringConstraints(pattern=r"^off_[A-Za-z0-9]+$")]
PassengerId = Annotated[str, StringConstraints(pattern=r"^pas_[A-Za-z0-9]+$")]


ChildAge = Annotated[int, Field(ge=2, le=17, strict=True)]

# Duffel lets at most nine passengers share one offer request.
MAX_PASSENGERS = 9


class FlightSearchRequest(BaseModel):
    origin: AirportCode
    destination: AirportCode
    departure_date: date
    # Set for a round trip: the return flight goes destination -> origin.
    return_date: date | None = None
    adults: int = Field(default=1, ge=1, le=MAX_PASSENGERS, strict=True)
    # One entry per child, their age on the day of travel (Duffel prices
    # passengers under 18 by age, not by a passenger type).
    child_ages: list[ChildAge] = Field(
        default_factory=list, max_length=MAX_PASSENGERS - 1
    )
    cabin_class: Literal["economy", "premium_economy", "business", "first"] = "economy"

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "origin": "SYD",
                    "destination": "MEL",
                    "departure_date": "2026-10-20",
                    "return_date": "2026-10-27",
                    "adults": 1,
                    "child_ages": [7],
                    "cabin_class": "economy",
                }
            ]
        }
    )

    @model_validator(mode="after")
    def validate_journey(self):
        if self.origin == self.destination:
            raise ValueError("Origin and destination must be different")
        if self.departure_date < datetime.now(timezone.utc).date():
            raise ValueError("Departure date must not be in the past")
        if self.return_date is not None and self.return_date < self.departure_date:
            raise ValueError("Return date must not be before the departure date")
        if self.adults + len(self.child_ages) > MAX_PASSENGERS:
            raise ValueError(
                f"At most {MAX_PASSENGERS} passengers can travel on one booking"
            )
        return self


class Airline(BaseModel):
    name: str
    iata_code: str | None


class Airport(BaseModel):
    name: str
    iata_code: str | None
    time_zone: str | None = None
    # For a "New York, US" caption under the airport code.
    city_name: str | None = None
    iata_country_code: str | None = None


class FlightSegment(BaseModel):
    id: str
    origin: Airport
    destination: Airport
    departing_at: datetime
    arriving_at: datetime
    marketing_carrier: Airline
    operating_carrier: Airline
    flight_number: str = Field(description="Marketing carrier's flight number")


class FlightSlice(BaseModel):
    id: str
    origin: Airport
    destination: Airport
    departing_at: datetime
    arriving_at: datetime
    stops: int = Field(ge=0, description="Connections plus intermediate segment stops")
    segments: list[FlightSegment] = Field(min_length=1)


class FlightPassenger(BaseModel):
    id: PassengerId
    type: str | None = None
    # Duffel returns an age, not a type, for passengers searched by age (children).
    age: int | None = None


class FlightOffer(BaseModel):
    id: str
    airline: Airline
    total_amount: Decimal = Field(ge=0)
    total_currency: str
    expires_at: datetime
    passengers: list[FlightPassenger] = Field(min_length=1)
    slices: list[FlightSlice] = Field(min_length=1)


class FlightSearchResponse(BaseModel):
    offer_request_id: str
    passengers: list[FlightPassenger] = Field(min_length=1)
    offers: list[FlightOffer]


class PriceConfirmRequest(BaseModel):
    expected_amount: Decimal = Field(ge=0, description="Price the user saw in search")
    expected_currency: CurrencyCode

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "expected_amount": "125.40",
                    "expected_currency": "AUD",
                }
            ]
        }
    )


class PricedOffer(BaseModel):
    offer: FlightOffer
    requires_instant_payment: bool
    price_guaranteed_until: datetime | None
    passenger_identity_documents_required: bool


class PriceConfirmResponse(PricedOffer):
    price_changed: bool
    previous_amount: Decimal
    previous_currency: str
