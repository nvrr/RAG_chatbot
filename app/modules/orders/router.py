from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user

from app.modules.orders import service
from app.modules.orders.schemas import OrderCreate, OrderResponse


order_router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@order_router.post(
    "/create-order",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    data: OrderCreate,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return service.create_order(data, session, current_user)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@order_router.patch(
    "/{order_id}/cancel",
    response_model=OrderResponse,
)
def cancel_order(
    order_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    try:
        return service.cancel_order(
            order_id, session, current_user
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )