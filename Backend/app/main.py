from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, flights, offers, orders, payments, places, users
from app.core.config import get_cors_origins, get_settings
from app.services.cache import RedisCache
from app.utils.log_manager import get_app_logger

logger = get_app_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.duffel_live_token and not settings.allow_live_duffel:
        logger.warning(
            "DUFFEL_ACCESS_TOKEN is a live token; order creation is disabled "
            "until ALLOW_LIVE_DUFFEL=true is set."
        )
    app.state.cache = RedisCache(settings.redis_host, settings.redis_port)
    # One shared client for the app's lifetime so connections are pooled across requests.
    async with httpx.AsyncClient() as client:
        app.state.http_client = client
        yield
    await app.state.cache.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(users.router)
app.include_router(places.router)
app.include_router(flights.router)
app.include_router(offers.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(admin.router)


@app.get("/", tags=["health"])
def health() -> dict[str, str]:
    """Liveness check: answers without touching the database, Redis or Duffel."""
    return {"message": "Flight Booking API"}
