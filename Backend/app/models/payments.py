import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class PaymentProvider:
    ESEWA = "esewa"
    KHALTI = "khalti"


class PaymentStatus:
    # Sent to the provider; we're waiting for the customer to pay.
    PENDING = "pending"
    # Payment confirmed by the provider and the Duffel booking is under way.
    PROCESSING = "processing"
    # Paid and booked.
    COMPLETE = "complete"
    # Not paid: cancelled at the provider or never finished.
    FAILED = "failed"
    # Paid, but Duffel would not book it: the customer must be refunded.
    BOOKING_FAILED = "booking_failed"


class Payment(SQLModel, table=True):
    __tablename__ = "payments"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="userindb.id", index=True)
    provider: str = Field(default=PaymentProvider.ESEWA, max_length=16)
    # Our id for the payment, sent to the provider and echoed back to us
    # (eSewa's transaction_uuid, Khalti's purchase_order_id).
    transaction_uuid: str = Field(unique=True, index=True)
    # The provider's id for the payment session, when it makes one (Khalti's pidx).
    provider_token: str | None = Field(default=None, unique=True, index=True)
    offer_id: str
    # The CreateOrderRequest to book once paid. Holds traveller details, so it
    # is cleared once the booking is made.
    booking_request: dict | None = Field(default=None, sa_column=Column(JSON))
    # The fare and seats as Duffel prices them.
    fare_amount: Decimal = Field(max_digits=12, decimal_places=3)
    fare_currency: str = Field(max_length=3)
    # What the customer pays, in NPR.
    total_amount: Decimal = Field(max_digits=12, decimal_places=2)
    status: str = Field(default=PaymentStatus.PENDING)
    # The provider's reference for the money moved, for refunds and support
    # (eSewa's transaction_code, Khalti's transaction_id).
    provider_ref: str | None = None
    duffel_order_id: str | None = None
    failure_reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
