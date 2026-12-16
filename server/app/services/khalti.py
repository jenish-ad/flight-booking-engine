"""Khalti ePayment (KPG-2): start a payment session and look up its result.

How a payment goes:
1. We ask Khalti, server to server, for a payment session (initiate). It
   answers with a pidx and a payment_url, and the browser goes there.
2. The customer pays on Khalti, which redirects them to our return_url with
   pidx, status and amounts in the query string. None of that is signed.
3. So we never trust the redirect: we look the pidx up with Khalti, using our
   secret key, and only a "Completed" lookup counts as paid.
"""

from decimal import Decimal

import httpx

from app.core.config import Settings

# Khalti takes amounts in paisa and nothing under Rs 10.
MIN_AMOUNT_PAISA = 1000

# Lookup statuses that mean the customer did not pay and never will on this pidx.
FAILED_STATUSES = {"User canceled", "Expired"}


class KhaltiError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def to_paisa(amount: Decimal) -> int:
    return int(amount * 100)


class KhaltiService:
    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client

    @property
    def configured(self) -> bool:
        return bool(self.settings.khalti_secret_key.get_secret_value().strip())

    async def _post(self, path: str, payload: dict) -> httpx.Response:
        if not self.configured:
            raise KhaltiError(
                503, "Khalti is not configured: KHALTI_SECRET_KEY is missing."
            )
        key = self.settings.khalti_secret_key.get_secret_value().strip()
        try:
            response = await self.client.post(
                f"{str(self.settings.khalti_base_url).rstrip('/')}{path}",
                json=payload,
                headers={"Authorization": f"Key {key}"},
                timeout=httpx.Timeout(20.0, connect=10.0),
                follow_redirects=False,
            )
        except httpx.TimeoutException:
            raise KhaltiError(504, "Khalti timed out. Please try again.") from None
        except httpx.RequestError:
            raise KhaltiError(
                502, "Unable to reach Khalti. Please try again later."
            ) from None
        if response.status_code == 401:
            raise KhaltiError(
                503, "Khalti rejected the server's key. Check KHALTI_SECRET_KEY."
            )
        return response

    async def initiate(
        self,
        purchase_order_id: str,
        amount_paisa: int,
        return_url: str,
        website_url: str,
    ) -> dict:
        """Start a payment session; returns Khalti's pidx and payment_url."""
        response = await self._post(
            "/epayment/initiate/",
            {
                "return_url": return_url,
                "website_url": website_url,
                "amount": amount_paisa,
                "purchase_order_id": purchase_order_id,
                "purchase_order_name": "Flight booking",
            },
        )
        try:
            body = response.json()
        except ValueError:
            body = None
        if (
            not response.is_success
            or not isinstance(body, dict)
            or not isinstance(body.get("pidx"), str)
            or not isinstance(body.get("payment_url"), str)
        ):
            raise KhaltiError(
                502, "Khalti could not start the payment. Please try again later."
            )
        return body

    async def lookup(self, pidx: str) -> dict:
        """Ask Khalti what happened to a payment.

        status is Completed, Pending, Initiated, Refunded, Partially Refunded,
        Expired or User canceled. Khalti answers the last two with HTTP 400,
        so the body is read whatever the code.
        """
        response = await self._post("/epayment/lookup/", {"pidx": pidx})
        try:
            body = response.json()
        except ValueError:
            body = None
        if (
            response.status_code not in (200, 400)
            or not isinstance(body, dict)
            or "status" not in body
        ):
            raise KhaltiError(
                502, "Khalti could not confirm the payment. Please try again later."
            )
        return body
