import uuid
from datetime import datetime
from decimal import Decimal

from sqlmodel import Session, func, or_, select

from app.models.orders import Order, OrderStatus
from app.models.users import UserInDB
from app.schemas.booking import OrderResponse


def create_order(session: Session, user_id: uuid.UUID, booked: OrderResponse) -> Order:
    order = Order(
        user_id=user_id,
        duffel_order_id=booked.id,
        booking_reference=booked.booking_reference,
        total_amount=booked.total_amount,
        total_currency=booked.total_currency,
    )
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


def get_user_order(
    session: Session, user_id: uuid.UUID, duffel_order_id: str
) -> Order | None:
    # Filtering by user_id is what stops one user from reading another's order.
    return session.exec(
        select(Order).where(
            Order.duffel_order_id == duffel_order_id, Order.user_id == user_id
        )
    ).first()


def list_user_orders(
    session: Session, user_id: uuid.UUID, limit: int, offset: int
) -> tuple[list[Order], int]:
    """One page of a user's orders, newest first, plus how many they have in all."""
    total = session.exec(
        select(func.count()).select_from(Order).where(Order.user_id == user_id)
    ).one()
    orders = session.exec(
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc(), Order.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return list(orders), total


def set_pending_cancellation(
    session: Session, order: Order, cancellation_id: str
) -> None:
    order.pending_cancellation_id = cancellation_id
    session.add(order)
    session.commit()


def mark_order_cancelled(
    session: Session, order: Order, cancelled_at: datetime
) -> None:
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = cancelled_at
    order.pending_cancellation_id = None
    session.add(order)
    session.commit()


# --- Admin: every user's orders. Only call these behind a permission check. ---


def search_orders(
    session: Session, query: str | None, status: str | None, limit: int, offset: int
) -> tuple[list[tuple[Order, str | None]], int]:
    """One page of all orders, newest first, each with its owner's email."""
    # Outer join, so an order still shows if its user row is ever gone.
    statement = select(Order, UserInDB.email).join(
        UserInDB, UserInDB.id == Order.user_id, isouter=True
    )
    if status:
        statement = statement.where(Order.status == status)
    if query:
        statement = statement.where(
            or_(
                Order.booking_reference.icontains(query, autoescape=True),
                Order.duffel_order_id.icontains(query, autoescape=True),
                UserInDB.email.icontains(query, autoescape=True),
            )
        )
    total = session.exec(select(func.count()).select_from(statement.subquery())).one()
    rows = session.exec(
        statement.order_by(Order.created_at.desc(), Order.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return list(rows), total


def get_order_with_email(
    session: Session, duffel_order_id: str
) -> tuple[Order, str | None] | None:
    return session.exec(
        select(Order, UserInDB.email)
        .join(UserInDB, UserInDB.id == Order.user_id, isouter=True)
        .where(Order.duffel_order_id == duffel_order_id)
    ).first()


def count_orders_by_status(session: Session) -> dict[str, int]:
    rows = session.exec(select(Order.status, func.count()).group_by(Order.status))
    return dict(rows.all())


def confirmed_value_by_currency(session: Session) -> list[tuple[str, Decimal]]:
    """Sum of confirmed orders per currency: amounts in different currencies can't be added."""
    return list(
        session.exec(
            select(Order.total_currency, func.sum(Order.total_amount))
            .where(Order.status == OrderStatus.CONFIRMED)
            .group_by(Order.total_currency)
            .order_by(Order.total_currency)
        ).all()
    )
