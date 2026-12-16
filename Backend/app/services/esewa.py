"""eSewa ePay v2: sign payment forms, check callbacks and look up payment status.

How a payment goes:
1. We sign the amount, our transaction id and product code with the merchant
   secret, and the browser POSTs those fields to eSewa's form URL.
2. The customer pays on eSewa, which redirects them to our success_url with a
   base64 `data` parameter: JSON signed with the same secret.
3. We check that signature, then ask eSewa's status API, server to server,
   before trusting the payment. The redirect alone passes through the browser.
"""

import base64
import binascii
import hashlib
import hmac
import json
from decimal import Decimal, InvalidOperation

import httpx

from app.core.config import Settings

# eSewa needs these three signed, in this order.
REQUEST_SIGNED_FIELDS = ("total_amount", "transaction_uuid", "product_code")

# What a callback must contain for us to use it.
CALLBACK_FIELDS = (
    "transaction_code",
    "status",
    "total_amount",
    "transaction_uuid",
    "product_code",
    "signed_field_names",
    "signature",
)


class EsewaError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def format_amount(amount: Decimal) -> str:
    return f"{amount:.2f}"


def parse_amount(value: object) -> Decimal:
    """Read an eSewa amount, which may come back as "1,000.0" or a number."""
    try:
        return Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        raise EsewaError(400, "eSewa sent an invalid amount.") from None


class EsewaService:
    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client

    def sign(self, values: dict[str, str], field_names: list[str]) -> str:
        """HMAC-SHA256, base64, over "name=value,name=value" in field_names order."""
        message = ",".join(f"{name}={values[name]}" for name in field_names)
        digest = hmac.new(
            self.settings.esewa_secret_key.get_secret_value().encode(),
            message.encode(),
            hashlib.sha256,
        ).digest()
        return base64.b64encode(digest).decode()

    def payment_form(
        self,
        transaction_uuid: str,
        total_amount: Decimal,
        success_url: str,
        failure_url: str,
    ) -> dict[str, str]:
        amount = format_amount(total_amount)
        fields = {
            "amount": amount,
            "tax_amount": "0",
            "total_amount": amount,
            "transaction_uuid": transaction_uuid,
            "product_code": self.settings.esewa_product_code,
            "product_service_charge": "0",
            "product_delivery_charge": "0",
            "success_url": success_url,
            "failure_url": failure_url,
            "signed_field_names": ",".join(REQUEST_SIGNED_FIELDS),
        }
        fields["signature"] = self.sign(fields, list(REQUEST_SIGNED_FIELDS))
        return fields

    def read_callback(self, data: str) -> dict[str, str]:
        """Decode the success redirect's `data` and check eSewa's signature on it."""
        # A "+" in an unencoded query string arrives as a space.
        encoded = data.strip().replace(" ", "+")
        try:
            decoded = base64.b64decode(encoded + "=" * (-len(encoded) % 4))
            callback = json.loads(decoded)
        except (binascii.Error, ValueError):
            raise EsewaError(400, "The eSewa response could not be read.") from None
        if not isinstance(callback, dict) or any(
            field not in callback for field in CALLBACK_FIELDS
        ):
            raise EsewaError(400, "The eSewa response is incomplete.")
        callback = {name: str(value) for name, value in callback.items()}

        field_names = callback["signed_field_names"].split(",")
        # The signature must cover at least the fields we act on.
        required = {"transaction_uuid", "total_amount", "status", "product_code"}
        if not required <= set(field_names) or any(
            name not in callback for name in field_names
        ):
            raise EsewaError(400, "The eSewa response is not signed correctly.")
        expected = self.sign(callback, field_names)
        if not hmac.compare_digest(expected, callback["signature"]):
            raise EsewaError(400, "The eSewa response is not signed correctly.")
        if callback["product_code"] != self.settings.esewa_product_code:
            raise EsewaError(400, "The eSewa response is for another merchant.")
        return callback

    async def payment_status(
        self, transaction_uuid: str, total_amount: Decimal
    ) -> dict:
        """Ask eSewa directly whether the payment went through.

        Returns its JSON: status is COMPLETE, PENDING, FULL_REFUND,
        PARTIAL_REFUND, AMBIGUOUS, NOT_FOUND or CANCELED.
        """
        try:
            response = await self.client.get(
                str(self.settings.esewa_status_url),
                params={
                    "product_code": self.settings.esewa_product_code,
                    "total_amount": format_amount(total_amount),
                    "transaction_uuid": transaction_uuid,
                },
                timeout=httpx.Timeout(20.0, connect=10.0),
                follow_redirects=False,
            )
        except httpx.TimeoutException:
            raise EsewaError(504, "eSewa timed out. Please try again.") from None
        except httpx.RequestError:
            raise EsewaError(
                502, "Unable to reach eSewa. Please try again later."
            ) from None
        try:
            body = response.json()
        except ValueError:
            body = None
        if (
            not response.is_success
            or not isinstance(body, dict)
            or "status" not in body
        ):
            raise EsewaError(
                502, "eSewa could not confirm the payment. Please try again later."
            )
        return body
