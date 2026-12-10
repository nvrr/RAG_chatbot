from fastapi import APIRouter, Depends, HTTPException,Request, Header
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user

from app.modules.orders.schemas import (
    CheckoutRequest,
    OrderResponse,
    PaymentOrderResponse,
    VerifyPaymentRequest,
)

from app.modules.orders.service import cancel_order, checkout, create_payment_order, get_all_orders, get_order_by_id, process_razorpay_webhook, verify_payment


order_router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@order_router.post(
    "/checkout",
    response_model=OrderResponse,
    status_code=201,
)
def checkout_order(
    data: CheckoutRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return checkout(data, session, current_user)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

@order_router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return get_order_by_id(
            order_id,
            session,
            current_user,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

            

@order_router.get("/", response_model=list[OrderResponse])
def get_all_orders_route(
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return get_all_orders(session, current_user)


@order_router.put("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order_route(
    order_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return cancel_order(order_id, session, current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))



@order_router.post(
    "/{order_id}/create-payment",
    response_model=PaymentOrderResponse,
)
def create_payment(
    order_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return create_payment_order(
            order_id,
            session,
            current_user,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to create payment with gateway",
        )



@order_router.post(
    "/{order_id}/verify-payment",
    response_model=OrderResponse,
)
def verify_order_payment(
    order_id: int,
    data: VerifyPaymentRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return verify_payment(
            order_id,
            data,
            session,
            current_user,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
    




@order_router.post("/razorpay-webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(...),
    session: Session = Depends(get_session),
):
    try:
        raw_body = await request.body()

        return process_razorpay_webhook(
            raw_body,
            x_razorpay_signature,
            session,
        )

    except ValueError as exc:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed",
        )













    