"""Staff-only endpoints. Every route checks a permission from app.core.roles."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from app.api.deps import AdminUser, DuffelServiceDep, SessionDep, require_permissions
from app.core.roles import ADMIN_PERMISSION, Perm
from app.crud import orders as order_crud
from app.crud.permissions import users_with_permission
from app.crud.users import count_orders, count_users, list_users
from app.models.orders import Order, OrderStatus
from app.models.users import UserInDB
from app.schemas.admin import (
    AdminOrderDetail,
    AdminOrderList,
    AdminOrderSummary,
    AdminStats,
    AdminUserList,
    AdminUserRead,
    BookedValue,
)
from app.schemas.booking import OrderId
from app.services.duffel import DuffelError
from app.utils.log_manager import get_app_logger

router = APIRouter(prefix="/admin", tags=["admin"])
logger = get_app_logger(__name__)

CanViewUsers = Annotated[
    UserInDB, Depends(require_permissions(ADMIN_PERMISSION, Perm.VIEW_USERS))
]
CanViewOrders = Annotated[
    UserInDB, Depends(require_permissions(ADMIN_PERMISSION, Perm.VIEW_ORDERS))
]
Search = Annotated[str | None, Query(max_length=254)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


def admin_summary(order: Order, email: str | None) -> AdminOrderSummary:
    return AdminOrderSummary(
        id=order.duffel_order_id,
        booking_reference=order.booking_reference,
        total_amount=order.total_amount,
        total_currency=order.total_currency,
        status=order.status,
        created_at=order.created_at,
        cancelled_at=order.cancelled_at,
        user_id=order.user_id,
        user_email=email,
    )


@router.get("/stats", response_model=AdminStats)
def read_stats(session: SessionDep, _: AdminUser) -> AdminStats:
    """Headline numbers for the admin overview, all from our own tables."""
    by_status = order_crud.count_orders_by_status(session)
    return AdminStats(
        users=count_users(session),
        orders=sum(by_status.values()),
        confirmed_orders=by_status.get(OrderStatus.CONFIRMED, 0),
        cancelled_orders=by_status.get(OrderStatus.CANCELLED, 0),
        booked_value=[
            BookedValue(currency=currency, amount=amount)
            for currency, amount in order_crud.confirmed_value_by_currency(session)
        ],
    )


@router.get("/users", response_model=AdminUserList)
def read_users(
    session: SessionDep,
    _: CanViewUsers,
    q: Search = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> AdminUserList:
    """Every user, sorted by email, with their role and how many orders they've made."""
    users, total = list_users(session, q.strip() if q else None, limit, offset)
    ids = [user.id for user in users]
    admins = users_with_permission(session, ADMIN_PERMISSION, ids)
    orders = count_orders(session, ids)
    return AdminUserList(
        users=[
            AdminUserRead(
                id=user.id,
                email=user.email,
                # A deactivated admin can't use the admin area, so don't badge them.
                is_admin=user.is_active and user.id in admins,
                is_active=user.is_active,
                order_count=orders.get(user.id, 0),
            )
            for user in users
        ],
        total=total,
    )


@router.get("/orders", response_model=AdminOrderList)
def read_orders(
    session: SessionDep,
    _: CanViewOrders,
    q: Search = None,
    status: Literal["confirmed", "cancelled"] | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> AdminOrderList:
    """Every user's orders, newest first.

    q matches part of the booking reference, the order id or the customer's
    email. Read from our table only, so listing makes no Duffel calls.
    """
    rows, total = order_crud.search_orders(
        session, q.strip() if q else None, status, limit, offset
    )
    return AdminOrderList(
        orders=[admin_summary(order, email) for order, email in rows], total=total
    )


@router.get("/orders/{order_id}", response_model=AdminOrderDetail)
async def read_order(
    order_id: OrderId,
    session: SessionDep,
    service: DuffelServiceDep,
    admin: CanViewOrders,
) -> AdminOrderDetail:
    """Any user's order: our record, plus the live itinerary from Duffel.

    If Duffel can't be reached the page still gets our record, with
    duffel_error saying why the itinerary is missing, instead of an error.
    """
    row = await run_in_threadpool(order_crud.get_order_with_email, session, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Order not found")
    order, email = row
    # Staff reading a customer's passenger details leaves a trail.
    logger.info("Admin user_id=%s viewed order %s", admin.id, order_id)

    try:
        live, error = await service.get_order(order_id), None
    except DuffelError as exc:
        logger.warning("Duffel couldn't load order %s: %s", order_id, exc.detail)
        live, error = None, exc.detail
    return AdminOrderDetail(
        summary=admin_summary(order, email), order=live, duffel_error=error
    )
