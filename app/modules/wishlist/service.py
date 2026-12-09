from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.wishlist.models import Wishlist
from app.modules.products.models import Product


def add_to_wishlist(
    product_id: int,
    session: Session,
    current_user,
):
    # Step 1: Check whether product exists and is not deleted
    product = session.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.is_deleted.is_(False),
            Product.status == "active",
        )
    )

    if not product:
        raise HTTPException(404, "Product not found")

    # Step 2: Check whether already wishlisted
    existing = session.scalar(
        select(Wishlist).where(
            Wishlist.user_id == current_user.id,
            Wishlist.product_id == product_id,
        )
    )

    if existing:
        raise HTTPException(409, "Product already in wishlist")

    # Step 3: Create wishlist entry
    wishlist = Wishlist(
        user_id=current_user.id,
        product_id=product_id,
    )

    try:
        session.add(wishlist)
        session.commit()
        session.refresh(wishlist)

        return wishlist

    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Product already in wishlist")



def get_wishlist(session: Session, current_user):
    wishlist_items = session.scalars(
        select(Wishlist)
        .where(Wishlist.user_id == current_user.id)
        .options(
            selectinload(Wishlist.product).selectinload(Product.images),
            selectinload(Wishlist.product).selectinload(Product.variants),
            selectinload(Wishlist.product).selectinload(Product.attributes),
        )
        .order_by(Wishlist.created_at.desc())
    ).all()

    return wishlist_items        


def remove_from_wishlist(
    product_id: int,
    session: Session,
    current_user,
):
    wishlist_item = session.scalar(
        select(Wishlist).where(
            Wishlist.user_id == current_user.id,
            Wishlist.product_id == product_id,
        )
    )

    if not wishlist_item:
        raise HTTPException(
            status_code=404,
            detail="Product not found in wishlist",
        )

    session.delete(wishlist_item)
    session.commit()

    return {"message": "Product removed from wishlist"}