from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config.database import get_session
from app.modules.wishlist.schemas import (
    WishlistCreateRequest,
    WishlistMessageResponse,
    WishlistResponse,
)
from app.modules.wishlist.service import add_to_wishlist, get_wishlist, remove_from_wishlist
from app.modules.roles.dependencies import require_permission


wishlist_router = APIRouter(
    prefix="/wishlist",
    tags=["Wishlist"],
)


@wishlist_router.post(
    "",
    response_model=WishlistResponse,
    status_code=201,
)
def add_to_wishlist_endpoint(
    data: WishlistCreateRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("wishlist.create")),
):
    return add_to_wishlist(
        product_id=data.product_id,
        session=session,
        current_user=current_user,
    )

@wishlist_router.get(
    "",
    response_model=list[WishlistResponse],
)
def get_wishlist_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("wishlist.read")),
):
    return get_wishlist(
        session=session,
        current_user=current_user,
    )


@wishlist_router.delete(
    "/{product_id}",
    response_model=WishlistMessageResponse,
)
def remove_from_wishlist_endpoint(
    product_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("wishlist.delete")),
):
    return remove_from_wishlist(
        product_id=product_id,
        session=session,
        current_user=current_user,
    )