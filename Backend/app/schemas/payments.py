from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

TransactionUuid = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]{1,64}$")]
KhaltiPidx = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{1,64}$")]


class EsewaPaymentForm(BaseModel):
    """Fields for the browser to POST to eSewa as an HTML form."""

    action_url: str = Field(description="eSewa's payment form URL")
    fields: dict[str, str] = Field(description="Hidden inputs, signed by the server")
    transaction_uuid: str


class EsewaVerifyRequest(BaseModel):
    data: str = Field(
        min_length=1,
        max_length=4096,
        description="The base64 `data` query parameter eSewa adds to success_url",
    )


class KhaltiPaymentStart(BaseModel):
    payment_url: str = Field(description="Send the browser here to pay on Khalti")
    transaction_uuid: str


class KhaltiVerifyRequest(BaseModel):
    pidx: KhaltiPidx = Field(description="The pidx Khalti adds to return_url")


class PaymentResult(BaseModel):
    status: str
    offer_id: str
    order_id: str | None = Field(
        default=None, description="Duffel order id once the booking is made"
    )
