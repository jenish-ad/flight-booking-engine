"""Responses for the staff-only /admin endpoints."""

import uuid
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.booking import OrderResponse, OrderSummary
from app.schemas.users import UserRead


class AdminUserRead(UserRead):
    is_admin: bool
    is_active: bool
    order_count: int


class AdminUserList(BaseModel):
    users: list[AdminUserRead]
    total: int = Field(description="Every user matching the search, for pagination")


class AdminOrderSummary(OrderSummary):
    user_id: uuid.UUID
    user_email: str | None = Field(description="None if the account no longer exists")


class AdminOrderList(BaseModel):
    orders: list[AdminOrderSummary]
    total: int = Field(description="Every order matching the filters, for pagination")


class AdminOrderDetail(BaseModel):
    summary: AdminOrderSummary = Field(description="From our database, always present")
    order: OrderResponse | None = Field(description="Live from Duffel, if it answered")
    duffel_error: str | None = Field(description="Why order is missing, if it is")


class BookedValue(BaseModel):
    currency: str
    amount: Decimal


class AdminStats(BaseModel):
    users: int
    orders: int
    confirmed_orders: int
    cancelled_orders: int
    booked_value: list[BookedValue] = Field(
        description="Confirmed orders' totals, one entry per currency: they can't be added up"
    )
