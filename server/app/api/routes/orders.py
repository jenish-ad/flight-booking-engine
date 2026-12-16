from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from sqlmodel import Session

from app.api.deps import CurrentUser, DuffelServiceDep, SessionDep
from app.crud import orders as crud
from app.models.orders import Order, OrderStatus
from app.models.users import UserInDB
from app.schemas.booking import (
    CancellationId,
    CreateOrderRequest,
    OrderCancellation,
    OrderId,
    OrderList,
    OrderResponse,
    OrderSummary,
)
from app.services.duffel import DuffelError
from app.utils.log_manager import get_app_logger

router = APIRouter(prefix="/orders", tags=["orders"])
logger = get_app_logger(__name__)


async def get_owned_order(session: Session, user: UserInDB, order_id: str) -> Order:
    # 404 rather than 403 so other users can't tell whether an order id exists.
    order = await run_in_threadpool(crud.get_user_order, session, user.id, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


def ensure_not_cancelled(order: Order) -> None:
    if order.status == OrderStatus.CANCELLED:
        raise HTTPException(status_code=409, detail="This order is already cancelled")


@router.post("", response_model=OrderResponse, status_code=201)
async def create_order(
    order: CreateOrderRequest,
    service: DuffelServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> OrderResponse:
    """Book the offer and pay from the Duffel balance.

    Call POST /offers/{offer_id}/price first: offers expire quickly and the
    amount sent here must match the confirmed price.
    """
    logger.info(
        "Creating order for user_id=%s offer_id=%s passengers=%d",
        current_user.id,
        order.offer_id,
        len(order.passengers),
    )
    try:
        booked = await service.create_order(order)
    except DuffelError as exc:
        logger.warning(
            "Order rejected for user_id=%s: %s %s",
            current_user.id,
            exc.status_code,
            exc.detail,
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None

    await run_in_threadpool(crud.create_order, session, current_user.id, booked)
    logger.info("Order %s created for user_id=%s", booked.id, current_user.id)
    return booked


@router.get("", response_model=OrderList)
async def list_orders(
    session: SessionDep,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OrderList:
    """The signed-in user's orders, newest first.

    Read from our own table (reference, total, status are saved at booking and
    on cancellation), so listing makes no Duffel calls. Open one with
    GET /orders/{order_id} for the live itinerary.
    """
    orders, total = await run_in_threadpool(
        crud.list_user_orders, session, current_user.id, limit, offset
    )
    return OrderList(
        orders=[
            OrderSummary(
                id=order.duffel_order_id,
                booking_reference=order.booking_reference,
                total_amount=order.total_amount,
                total_currency=order.total_currency,
                status=order.status,
                created_at=order.created_at,
                cancelled_at=order.cancelled_at,
            )
            for order in orders
        ],
        total=total,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: OrderId,
    service: DuffelServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> OrderResponse:
    """One of the signed-in user's orders, read live from Duffel."""
    await get_owned_order(session, current_user, order_id)
    try:
        return await service.get_order(order_id)
    except DuffelError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None


@router.post(
    "/{order_id}/cancellations", response_model=OrderCancellation, status_code=201
)
async def request_cancellation(
    order_id: OrderId,
    service: DuffelServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> OrderCancellation:
    """Get a refund quote. The order is not cancelled until the quote is confirmed."""
    logger.info(
        "Cancellation quote for order %s by user_id=%s", order_id, current_user.id
    )
    order = await get_owned_order(session, current_user, order_id)
    ensure_not_cancelled(order)
    try:
        quote = await service.create_cancellation(order.duffel_order_id)
    except DuffelError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None

    await run_in_threadpool(crud.set_pending_cancellation, session, order, quote.id)
    return quote


@router.post(
    "/{order_id}/cancellations/{cancellation_id}/confirm",
    response_model=OrderCancellation,
)
async def confirm_cancellation(
    order_id: OrderId,
    cancellation_id: CancellationId,
    service: DuffelServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> OrderCancellation:
    """Confirm the latest refund quote; Duffel then cancels the order."""
    order = await get_owned_order(session, current_user, order_id)
    ensure_not_cancelled(order)
    # Only the latest quote requested for this order can be confirmed.
    if order.pending_cancellation_id != cancellation_id:
        raise HTTPException(status_code=404, detail="Cancellation not found")
    try:
        cancellation = await service.confirm_cancellation(cancellation_id)
    except DuffelError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None

    logger.info("Order %s cancelled by user_id=%s", order_id, current_user.id)
    # Marked cancelled only after Duffel confirms, so a failed call leaves it bookable.
    await run_in_threadpool(
        crud.mark_order_cancelled,
        session,
        order,
        cancellation.confirmed_at or datetime.now(UTC),
    )
    return cancellation
