
from fastapi import APIRouter, Depends, Request, Header
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user

from app.modules.payments.service import (
    create_payment_order,
    verify_payment,
    process_razorpay_webhook,
)

from app.modules.payments.schemas import (
    PaymentCheckoutResponse,
    PaymentVerifyRequest,
    PaymentVerifyResponse,
)


payment_router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


@payment_router.post(
    "/create/{order_id}",
    response_model=PaymentCheckoutResponse,
)
def create_payment(
    order_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    result = create_payment_order(
        order_id=order_id,
        session=session,
        current_user=current_user,
    )

    payment = result["payment"]

    return PaymentCheckoutResponse(
        id=payment.id,
        order_id=payment.order_id,
        gateway_order_id=payment.gateway_order_id,
        amount=payment.amount,
        currency=payment.currency,
        status=payment.status,
        key_id=result["key_id"],
    )


@payment_router.post(
    "/verify",
    response_model=PaymentVerifyResponse,
)
def verify_payment_endpoint(
    data: PaymentVerifyRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    result = verify_payment(
        data=data,
        session=session,
        current_user=current_user,
    )

    order = result["order"]

    return PaymentVerifyResponse(
        message=result["message"],
        order_id=order.id,
        order_status=order.status.value,
        payment_status=order.payment_status.value,
    )


@payment_router.post("/webhook")
async def razorpay_webhook(
    request: Request,
    signature: str = Header(..., alias="X-Razorpay-Signature"),
    event_id: str | None = Header(None, alias="x-razorpay-event-id"),
    session: Session = Depends(get_session),
):
    raw_body = await request.body()

    if not event_id:
        raise HTTPException(
            status_code=400,
            detail="Razorpay event ID is missing",
        )

    return process_razorpay_webhook(
        raw_body=raw_body,
        signature=signature,
        event_id=event_id,
        session=session,
    )