import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlmodel import Session, select, update

from app.models.payments import Payment, PaymentStatus


def create_payment(
    session: Session,
    provider: str,
    user_id: uuid.UUID,
    offer_id: str,
    booking_request: dict,
    fare_amount: Decimal,
    fare_currency: str,
    total_amount: Decimal,
) -> Payment:
    payment = Payment(
        provider=provider,
        user_id=user_id,
        transaction_uuid=str(uuid.uuid4()),
        offer_id=offer_id,
        booking_request=booking_request,
        fare_amount=fare_amount,
        fare_currency=fare_currency,
        total_amount=total_amount,
    )
    session.add(payment)
    session.commit()
    session.refresh(payment)
    return payment


def get_user_payment(
    session: Session, user_id: uuid.UUID, provider: str, transaction_uuid: str
) -> Payment | None:
    # Filtering by user_id stops one user from completing another's payment.
    return session.exec(
        select(Payment).where(
            Payment.transaction_uuid == transaction_uuid,
            Payment.provider == provider,
            Payment.user_id == user_id,
        )
    ).first()


def get_user_payment_by_token(
    session: Session, user_id: uuid.UUID, provider: str, provider_token: str
) -> Payment | None:
    return session.exec(
        select(Payment).where(
            Payment.provider_token == provider_token,
            Payment.provider == provider,
            Payment.user_id == user_id,
        )
    ).first()


def set_provider_token(session: Session, payment: Payment, token: str) -> None:
    payment.provider_token = token
    session.add(payment)
    session.commit()


def claim_payment(session: Session, payment: Payment, provider_ref: str) -> bool:
    """Move a payment to processing; False if another request got there first.

    One UPDATE with the status in its WHERE clause, so two callbacks arriving
    together can't both book the flight. A failed payment can be claimed too:
    the provider's status API, checked before this, has the final say.
    """
    result = session.exec(
        update(Payment)
        .where(
            Payment.id == payment.id,
            Payment.status.in_([PaymentStatus.PENDING, PaymentStatus.FAILED]),
        )
        .values(status=PaymentStatus.PROCESSING, provider_ref=provider_ref)
    )
    session.commit()
    session.refresh(payment)
    return result.rowcount == 1


def mark_payment_booked(session: Session, payment: Payment, order_id: str) -> None:
    payment.status = PaymentStatus.COMPLETE
    payment.duffel_order_id = order_id
    payment.booking_request = None
    payment.completed_at = datetime.now(UTC)
    session.add(payment)
    session.commit()


def mark_payment_failed(
    session: Session, payment: Payment, status: str, reason: str
) -> None:
    payment.status = status
    payment.failure_reason = reason
    session.add(payment)
    session.commit()
