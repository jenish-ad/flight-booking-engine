import os
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, EmailStr, HttpUrl, SecretStr, field_validator

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseModel):
    database_url: str

    secret_key: SecretStr
    algorithm: str
    access_token_expire_minutes: int

    mail_username: str
    mail_password: SecretStr
    mail_from: EmailStr
    mail_server: str
    mail_port: int

    duffel_access_token: SecretStr = SecretStr("")
    duffel_base_url: HttpUrl
    # Live tokens book real tickets paid from the real Duffel balance.
    allow_live_duffel: bool = False

    # Where password-reset links point.
    frontend_url: HttpUrl = HttpUrl("http://localhost:3000")

    redis_host: str
    redis_port: int

    # eSewa ePay v2. Defaults are eSewa's public sandbox (UAT) values;
    # production needs the merchant code and secret from eSewa.
    esewa_product_code: str = "EPAYTEST"
    esewa_secret_key: SecretStr = SecretStr("8gBm/:&EnhH.1/q")
    esewa_form_url: HttpUrl = HttpUrl(
        "https://rc-epay.esewa.com.np/api/epay/main/v2/form"
    )
    esewa_status_url: HttpUrl = HttpUrl(
        "https://rc.esewa.com.np/api/epay/transaction/status/"
    )
    # Khalti ePayment (KPG-2). The secret key comes from test-admin.khalti.com
    # (sandbox) or admin.khalti.com (live); Khalti is off until it is set.
    khalti_secret_key: SecretStr = SecretStr("")
    khalti_base_url: HttpUrl = HttpUrl("https://dev.khalti.com/api/v2/")

    # eSewa and Khalti only take NPR: rupees per unit of each fare currency.
    # Fares in a currency missing here can't be paid with either.
    npr_rates: dict[str, Decimal] = {}

    @field_validator("npr_rates", mode="before")
    @classmethod
    def parse_npr_rates(cls, value: object) -> object:
        """Read "USD=137.5,EUR=150" into {"USD": Decimal("137.5"), ...}."""
        if not isinstance(value, str):
            return value
        rates: dict[str, Decimal] = {"NPR": Decimal(1)}
        for pair in filter(None, (part.strip() for part in value.split(","))):
            code, _, rate = pair.partition("=")
            try:
                parsed = Decimal(rate.strip())
            except InvalidOperation:
                raise ValueError(f"Invalid NPR_RATES entry: {pair!r}") from None
            if not parsed.is_finite() or parsed <= 0:
                raise ValueError(f"Invalid NPR_RATES entry: {pair!r}")
            rates[code.strip().upper()] = parsed
        return rates

    @property
    def duffel_live_token(self) -> bool:
        token = self.duffel_access_token.get_secret_value().strip()
        return bool(token) and not token.startswith("duffel_test_")


@lru_cache
def get_settings() -> Settings:
    # Environment variables take precedence over the local .env file.
    load_dotenv(ENV_FILE)
    return Settings(
        database_url=os.getenv("DATABASE_URL"),
        secret_key=os.getenv("SECRET_KEY"),
        algorithm=os.getenv("ALGORITHM"),
        access_token_expire_minutes=os.getenv("ACCESS_TOKEN_EXPIRE"),
        mail_username=os.getenv("MAIL_USERNAME"),
        mail_password=os.getenv("MAIL_PASSWORD"),
        mail_from=os.getenv("MAIL_FROM_NAME"),
        mail_server=os.getenv("MAIL_SERVER"),
        mail_port=os.getenv("MAIL_PORT"),
        duffel_access_token=os.getenv("DUFFEL_ACCESS_TOKEN", ""),
        duffel_base_url=os.getenv("DUFFEL_BASE_URL"),
        allow_live_duffel=os.getenv("ALLOW_LIVE_DUFFEL", "false"),
        frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000"),
        redis_host=os.getenv("REDIS_HOST", "localhost"),
        redis_port=os.getenv("REDIS_PORT", "6379"),
        esewa_product_code=os.getenv("ESEWA_PRODUCT_CODE", "EPAYTEST"),
        esewa_secret_key=os.getenv("ESEWA_SECRET_KEY", "8gBm/:&EnhH.1/q"),
        esewa_form_url=os.getenv(
            "ESEWA_FORM_URL", "https://rc-epay.esewa.com.np/api/epay/main/v2/form"
        ),
        esewa_status_url=os.getenv(
            "ESEWA_STATUS_URL", "https://rc.esewa.com.np/api/epay/transaction/status/"
        ),
        khalti_secret_key=os.getenv("KHALTI_SECRET_KEY", ""),
        khalti_base_url=os.getenv("KHALTI_BASE_URL", "https://dev.khalti.com/api/v2/"),
        npr_rates=os.getenv("NPR_RATES", ""),
    )


def get_cors_origins() -> list[str]:
    """Browser origins allowed to call the API directly, from CORS_ORIGINS.

    Read on its own (not via Settings) because middleware is added when the app
    is imported, and importing must not require the full configuration. The
    Next.js frontend proxies through its own server, so it needn't be listed.
    """
    load_dotenv(ENV_FILE)
    raw = os.getenv("CORS_ORIGINS", "")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
