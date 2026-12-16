"""Pay with eSewa or Khalti, then book the flight.

Both follow the same shape: price the booking in NPR from Duffel's live
price, send the customer to the provider, confirm the payment with the
provider server to server, and only then book with Duffel.
"""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlmodel import Session

from app.api.deps import (
    CurrentUser,
    DuffelServiceDep,
    EsewaServiceDep,
    KhaltiServiceDep,
    SessionDep,
    SettingsDep,
)
from app.core.config import Settings
from app.crud import orders as order_crud
from app.crud import payments as crud
from app.models.payments import Payment, PaymentProvider, PaymentStatus
from app.models.users import UserInDB
from app.schemas.booking import CreateOrderRequest
from app.schemas.payments import (
    EsewaPaymentForm,
    EsewaVerifyRequest,
    KhaltiPaymentStart,
    KhaltiVerifyRequest,
    PaymentResult,
    TransactionUuid,
)
from app.services.duffel import DuffelError, DuffelService
from app.services.esewa import EsewaError, parse_amount
from app.services.khalti import (
    FAILED_STATUSES,
    MIN_AMOUNT_PAISA,
    KhaltiError,
    to_paisa,
)
from app.utils.log_manager import get_app_logger

router = APIRouter(prefix="/payments", tags=["payments"])
logger = get_app_logger(__name__)

PROVIDER_NAMES = {PaymentProvider.ESEWA: "eSewa", PaymentProvider.KHALTI: "Khalti"}


def result(payment: Payment) -> PaymentResult:
    return PaymentResult(
        status=payment.status,
        offer_id=payment.offer_id,
        order_id=payment.duffel_order_id,
    )


def frontend_url(settings: Settings) -> str:
    return str(settings.frontend_url).rstrip("/")


async def price_in_npr(
    order: CreateOrderRequest,
    duffel: DuffelService,
    settings: Settings,
    provider_name: str,
) -> tuple[Decimal, Decimal]:
    """The booking's live price from Duffel, and what that is in NPR.

    The amount charged comes from Duffel, never from the browser.
    """
    rate = settings.npr_rates.get(order.currency)
    if rate is None:
        raise HTTPException(
            status_code=422,
            detail=(
                f"{provider_name} can't take payment for fares in {order.currency} yet."
            ),
        )
    try:
        duffel.ensure_booking_enabled()
        offer = (await duffel.get_offer(order.offer_id)).offer
        if offer.expires_at <= datetime.now(UTC):
            raise DuffelError(410, "This offer has expired. Please search again.")
        if offer.total_amount != order.amount or offer.total_currency != order.currency:
            raise DuffelError(
                409, "The price has changed. Re-check the fare before paying."
            )
        fare_total = await duffel.order_total(order)
    except DuffelError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    return fare_total, (fare_total * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)


async def create_pending_payment(
    session: Session,
    provider: str,
    user: UserInDB,
    order: CreateOrderRequest,
    fare_total: Decimal,
    total_npr: Decimal,
) -> Payment:
    payment = await run_in_threadpool(
        crud.create_payment,
        session,
        provider,
        user.id,
        order.offer_id,
        order.model_dump(mode="json"),
        fare_total,
        order.currency,
        total_npr,
    )
    logger.info(
        "%s payment %s started by user_id=%s for offer %s: NPR %s",
        PROVIDER_NAMES[provider],
        payment.transaction_uuid,
        user.id,
        order.offer_id,
        total_npr,
    )
    return payment


def ensure_payable(payment: Payment) -> None:
    """Stop a payment that is booked, being booked, or paid but unbookable."""
    if payment.status == PaymentStatus.PROCESSING:
        raise HTTPException(
            status_code=409, detail="This payment is already being booked."
        )
    if payment.status == PaymentStatus.BOOKING_FAILED:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Your payment ({PROVIDER_NAMES[payment.provider]} ref "
                f"{payment.provider_ref}) was received, but the airline could not "
                "confirm the booking. It will be refunded."
            ),
        )


async def book_paid_payment(
    session: Session,
    payment: Payment,
    provider_ref: str,
    duffel: DuffelService,
    user: UserInDB,
) -> PaymentResult:
    """Book the flight for a payment the provider has confirmed."""
    name = PROVIDER_NAMES[payment.provider]
    claimed = await run_in_threadpool(
        crud.claim_payment, session, payment, provider_ref
    )
    if not claimed:
        raise HTTPException(
            status_code=409, detail="This payment is already being booked."
        )
    logger.info(
        "%s payment %s confirmed (ref %s); booking offer %s",
        name,
        payment.transaction_uuid,
        provider_ref,
        payment.offer_id,
    )

    try:
        order = CreateOrderRequest.model_validate(payment.booking_request)
        booked = await duffel.create_order(order)
    except Exception as exc:
        detail = exc.detail if isinstance(exc, DuffelError) else "Unexpected error."
        # Paid but not booked: someone has to refund this, so make it loud.
        logger.error(
            "%s payment %s (ref %s) was paid but booking failed: %s",
            name,
            payment.transaction_uuid,
            provider_ref,
            detail,
        )
        await run_in_threadpool(
            crud.mark_payment_failed,
            session,
            payment,
            PaymentStatus.BOOKING_FAILED,
            detail,
        )
        if not isinstance(exc, DuffelError):
            raise
        raise HTTPException(
            status_code=502,
            detail=(
                f"Your payment ({name} ref {provider_ref}) was received, but the "
                f"airline could not confirm the booking: {detail} It will be refunded."
            ),
        ) from None

    await run_in_threadpool(order_crud.create_order, session, user.id, booked)
    await run_in_threadpool(crud.mark_payment_booked, session, payment, booked.id)
    logger.info(
        "Order %s booked from %s payment %s", booked.id, name, payment.transaction_uuid
    )
    return result(payment)


# eSewa


def amount_matches(value: object, expected: Decimal) -> bool:
    try:
        return parse_amount(value) == expected
    except EsewaError:
        return False


async def get_owned_payment(
    session: Session, user: UserInDB, provider: str, transaction_uuid: str
) -> Payment:
    # 404 rather than 403 so other users can't tell whether a payment exists.
    payment = await run_in_threadpool(
        crud.get_user_payment, session, user.id, provider, transaction_uuid
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.post("/esewa", response_model=EsewaPaymentForm, status_code=201)
async def start_esewa_payment(
    order: CreateOrderRequest,
    duffel: DuffelServiceDep,
    esewa: EsewaServiceDep,
    session: SessionDep,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> EsewaPaymentForm:
    """Price the booking in NPR and return a signed form to POST to eSewa.

    Takes the same body as POST /orders. Nothing is booked until eSewa
    confirms the payment through POST /payments/esewa/verify.
    """
    fare_total, total_npr = await price_in_npr(order, duffel, settings, "eSewa")
    payment = await create_pending_payment(
        session, PaymentProvider.ESEWA, current_user, order, fare_total, total_npr
    )
    frontend = frontend_url(settings)
    return EsewaPaymentForm(
        action_url=str(settings.esewa_form_url),
        fields=esewa.payment_form(
            payment.transaction_uuid,
            total_npr,
            success_url=f"{frontend}/booking/esewa/success",
            failure_url=(
                f"{frontend}/booking/esewa/failure"
                f"?transaction_uuid={payment.transaction_uuid}"
            ),
        ),
        transaction_uuid=payment.transaction_uuid,
    )


@router.post("/esewa/verify", response_model=PaymentResult)
async def verify_esewa_payment(
    body: EsewaVerifyRequest,
    duffel: DuffelServiceDep,
    esewa: EsewaServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> PaymentResult:
    """Confirm an eSewa payment from its success redirect, then book the flight.

    Safe to call again: a payment that is already booked returns its order.
    """
    try:
        callback = esewa.read_callback(body.data)
    except EsewaError as exc:
        logger.warning(
            "Rejected eSewa callback for user_id=%s: %s", current_user.id, exc
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None

    payment = await get_owned_payment(
        session, current_user, PaymentProvider.ESEWA, callback["transaction_uuid"]
    )
    if payment.status == PaymentStatus.COMPLETE:
        return result(payment)
    ensure_payable(payment)

    if not amount_matches(callback["total_amount"], payment.total_amount):
        raise HTTPException(
            status_code=400, detail="The eSewa amount doesn't match this booking."
        )
    if callback["status"] != "COMPLETE":
        raise HTTPException(
            status_code=409, detail="eSewa has not completed this payment."
        )

    # The redirect went through the browser: confirm with eSewa directly.
    try:
        status = await esewa.payment_status(
            payment.transaction_uuid, payment.total_amount
        )
    except EsewaError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    if status.get("status") != "COMPLETE" or (
        "total_amount" in status
        and not amount_matches(status["total_amount"], payment.total_amount)
    ):
        logger.warning(
            "eSewa status for %s is %s", payment.transaction_uuid, status.get("status")
        )
        raise HTTPException(
            status_code=409, detail="eSewa has not completed this payment."
        )

    return await book_paid_payment(
        session, payment, callback["transaction_code"], duffel, current_user
    )


@router.post("/esewa/{transaction_uuid}/cancel", response_model=PaymentResult)
async def cancel_esewa_payment(
    transaction_uuid: TransactionUuid,
    esewa: EsewaServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> PaymentResult:
    """Mark an unfinished payment as failed, after eSewa's failure redirect.

    eSewa is asked first, so a payment that did go through is never dropped.
    """
    payment = await get_owned_payment(
        session, current_user, PaymentProvider.ESEWA, transaction_uuid
    )
    if payment.status != PaymentStatus.PENDING:
        return result(payment)

    try:
        status = await esewa.payment_status(
            payment.transaction_uuid, payment.total_amount
        )
    except EsewaError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    if status.get("status") == "COMPLETE":
        raise HTTPException(
            status_code=409,
            detail="eSewa shows this payment as complete. Please contact support.",
        )

    await run_in_threadpool(
        crud.mark_payment_failed,
        session,
        payment,
        PaymentStatus.FAILED,
        f"eSewa status: {status.get('status')}",
    )
    return result(payment)


# Khalti


@router.post("/khalti", response_model=KhaltiPaymentStart, status_code=201)
async def start_khalti_payment(
    order: CreateOrderRequest,
    duffel: DuffelServiceDep,
    khalti: KhaltiServiceDep,
    session: SessionDep,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> KhaltiPaymentStart:
    """Price the booking in NPR and open a Khalti payment session.

    Takes the same body as POST /orders. Send the browser to payment_url;
    nothing is booked until POST /payments/khalti/verify confirms the payment.
    """
    if not khalti.configured:
        raise HTTPException(status_code=503, detail="Khalti payments aren't set up.")
    fare_total, total_npr = await price_in_npr(order, duffel, settings, "Khalti")
    amount_paisa = to_paisa(total_npr)
    if amount_paisa < MIN_AMOUNT_PAISA:
        raise HTTPException(
            status_code=422, detail="Khalti only takes payments of Rs 10 or more."
        )

    payment = await create_pending_payment(
        session, PaymentProvider.KHALTI, current_user, order, fare_total, total_npr
    )
    frontend = frontend_url(settings)
    try:
        session_info = await khalti.initiate(
            payment.transaction_uuid,
            amount_paisa,
            return_url=f"{frontend}/booking/khalti/return",
            website_url=frontend,
        )
    except KhaltiError as exc:
        await run_in_threadpool(
            crud.mark_payment_failed,
            session,
            payment,
            PaymentStatus.FAILED,
            f"Khalti initiate: {exc.detail}",
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None

    await run_in_threadpool(
        crud.set_provider_token, session, payment, session_info["pidx"]
    )
    return KhaltiPaymentStart(
        payment_url=session_info["payment_url"],
        transaction_uuid=payment.transaction_uuid,
    )


@router.post("/khalti/verify", response_model=PaymentResult)
async def verify_khalti_payment(
    body: KhaltiVerifyRequest,
    duffel: DuffelServiceDep,
    khalti: KhaltiServiceDep,
    session: SessionDep,
    current_user: CurrentUser,
) -> PaymentResult:
    """Look a Khalti payment up after its redirect, then book the flight.

    Answers status "failed" when the customer cancelled or the session
    expired. Safe to call again: a payment already booked returns its order.
    """
    payment = await run_in_threadpool(
        crud.get_user_payment_by_token,
        session,
        current_user.id,
        PaymentProvider.KHALTI,
        body.pidx,
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.status in (PaymentStatus.COMPLETE, PaymentStatus.FAILED):
        return result(payment)
    ensure_payable(payment)

    # Khalti's redirect isn't signed: only its lookup API is trusted.
    try:
        lookup = await khalti.lookup(body.pidx)
    except KhaltiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    status = lookup.get("status")

    if status in FAILED_STATUSES:
        await run_in_threadpool(
            crud.mark_payment_failed,
            session,
            payment,
            PaymentStatus.FAILED,
            f"Khalti status: {status}",
        )
        return result(payment)
    if status != "Completed":
        # Pending, Initiated, Refunded...: Khalti says to hold, not to book.
        logger.warning("Khalti status for %s is %s", payment.transaction_uuid, status)
        raise HTTPException(
            status_code=409,
            detail=f"Khalti has not completed this payment (status: {status}).",
        )
    if lookup.get("total_amount") != to_paisa(payment.total_amount):
        logger.warning(
            "Khalti amount for %s is %s, expected %s paisa",
            payment.transaction_uuid,
            lookup.get("total_amount"),
            to_paisa(payment.total_amount),
        )
        raise HTTPException(
            status_code=400, detail="The Khalti amount doesn't match this booking."
        )

    return await book_paid_payment(
        session,
        payment,
        str(lookup.get("transaction_id") or body.pidx),
        duffel,
        current_user,
    )
