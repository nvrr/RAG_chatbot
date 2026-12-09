from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.cart.schemas import AddToCartRequest, CartItemDetailsResponse,  CartResponse, UpdateCartItemRequest, CartMessageResponse
from app.modules.cart.service import add_to_cart, get_cart, update_cart_item, remove_cart_item, clear_cart
from app.modules.roles.dependencies import require_permission

cart_router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)


@cart_router.post(
    "/add-item",
    response_model=CartItemDetailsResponse,
    status_code=201,
)
def add_to_cart_endpoint(
    data: AddToCartRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("cart.create")),
):
    return add_to_cart(
        variant_id=data.variant_id,
        quantity=data.quantity,
        session=session,
        current_user=current_user,
    )


@cart_router.get(
    "/all-items",
    response_model=CartResponse,
)
def get_cart_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("cart.read")),
):
    return get_cart(
        session=session,
        current_user=current_user,
    )


@cart_router.patch(
    "/update-item/{item_id}",
    response_model=CartItemDetailsResponse,
)
def update_cart_item_endpoint(
    item_id: int,
    data: UpdateCartItemRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("cart.update")),
):
    return update_cart_item(
        item_id=item_id,
        quantity=data.quantity,
        session=session,
        current_user=current_user,
    )    


@cart_router.delete(
    "/remove-item/{item_id}",
    response_model=CartMessageResponse,
)
def remove_cart_item_endpoint(
    item_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("cart.delete")),
):
    return remove_cart_item(
        item_id=item_id,
        session=session,
        current_user=current_user,
    )



@cart_router.delete(
    "/remove-all-items",
    response_model=CartMessageResponse,
)
def clear_cart_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("cart.delete")),
):
    return clear_cart(
        session=session,
        current_user=current_user,
    )




