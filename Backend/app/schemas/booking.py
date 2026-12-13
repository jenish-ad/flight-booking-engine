from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.schemas.flight import (
    CurrencyCode,
    FlightPassenger,
    FlightSlice,
    OfferId,
    PassengerId,
)
from app.schemas.seat_map import ServiceId

PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]

PhoneNumber = Annotated[str, StringConstraints(pattern=r"^\+[1-9]\d{6,14}$")]

OrderId = Annotated[str, StringConstraints(pattern=r"^ord_[A-Za-z0-9]+$")]
CancellationId = Annotated[str, StringConstraints(pattern=r"^ore_[A-Za-z0-9]+$")]


class OrderPassenger(BaseModel):
    id: PassengerId
    title: Literal["mr", "ms", "mrs", "miss", "dr"]
    gender: Literal["m", "f"]
    given_name: PersonName
    family_name: PersonName
    born_on: date
    email: EmailStr
    phone_number: PhoneNumber = Field(description="E.164 format")

    @field_validator("born_on")
    @classmethod
    def validate_born_on(cls, value: date) -> date:
        if value >= datetime.now(UTC).date():
            raise ValueError("Date of birth must be in the past")
        return value


class CreateOrderRequest(BaseModel):
    offer_id: OfferId
    passengers: list[OrderPassenger] = Field(min_length=1, max_length=9)
    amount: Decimal = Field(
        ge=0,
        description="Flight price from /price; seat prices are added by the server",
    )
    currency: CurrencyCode
    services: list[ServiceId] = Field(
        default=[],
        max_length=50,
        description="Seat service ids (ase_...) from /seat-maps",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "offer_id": "off_0000AEdGRhtp5AUUiJnF9N",
                    "passengers": [
                        {
                            "id": "pas_0000AEdGRhtp5AUUiJnF9M",
                            "title": "ms",
                            "gender": "f",
                            "given_name": "Jane",
                            "family_name": "Doe",
                            "born_on": "1990-05-15",
                            "email": "jane.doe@example.com",
                            "phone_number": "+61400000000",
                        }
                    ],
                    "amount": "125.40",
                    "currency": "AUD",
                    "services": ["ase_0000AEdGRhtp5AUUiJnF9P"],
                }
            ]
        }
    )

    @model_validator(mode="after")
    def validate_unique_passengers(self):
        ids = [passenger.id for passenger in self.passengers]
        if len(ids) != len(set(ids)):
            raise ValueError("Passenger ids must be unique")
        if len(self.services) != len(set(self.services)):
            raise ValueError("Service ids must be unique")
        return self


class OrderResponse(BaseModel):
    id: str
    booking_reference: str
    total_amount: Decimal
    total_currency: str
    created_at: datetime
    cancelled_at: datetime | None = None
    slices: list[FlightSlice]
    # Who's travelling, by type only ("adult", "child"): no names or contact details.
    passengers: list[FlightPassenger] = []


class OrderSummary(BaseModel):
    """A row of the signed-in user's order history, read from our database."""

    id: str = Field(description="Duffel order id (ord_...)")
    booking_reference: str
    total_amount: Decimal
    total_currency: str
    status: Literal["confirmed", "cancelled"]
    created_at: datetime
    cancelled_at: datetime | None = None


class OrderList(BaseModel):
    orders: list[OrderSummary]
    total: int = Field(description="All of the user's orders, for pagination")


class OrderCancellation(BaseModel):
    id: str = Field(description="Send this to the confirm endpoint to cancel the order")
    order_id: str
    refund_amount: Decimal | None = Field(
        description="Null if the airline has not said how much will be refunded"
    )
    refund_currency: str | None
    refund_to: str | None
    expires_at: datetime = Field(description="Confirm before this time")
    confirmed_at: datetime | None
