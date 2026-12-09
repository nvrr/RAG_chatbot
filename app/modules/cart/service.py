from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.cart.models import Cart, CartItem
from app.modules.products.models import Product, ProductVariant


def build_cart_item_response(item):
    product = item.variant.product

    return {
        "id": item.id,
        "quantity": item.quantity,
        "is_available": item.is_available,
        "product_id": product.id,
        "product_name": product.name,
        "brand": product.brand,
        "variant_id": item.variant.id,
        "price": item.variant.price,
        "color": item.variant.color,
        "size": item.variant.size,
        "stock": item.variant.stock,
        "images": product.images,
    }

def add_to_cart(
    variant_id: int,
    quantity: int,
    session: Session,
    current_user,
):
    # Step 1: Check variant
    variant = session.scalar(
        select(ProductVariant)
        .join(ProductVariant.product)
        .where(
            ProductVariant.id == variant_id,
            Product.status == "active",
            Product.is_deleted.is_(False),
        )
    )

    if not variant:
        raise HTTPException(404, "Product variant not found or unavailable")

    
    if variant.stock <= 0:
        raise HTTPException(400, "Product is out of stock")

    # Step 2: Get user's cart
    cart = session.scalar(
        select(Cart).where(Cart.user_id == current_user.id)
    )

    if not cart:
        cart = Cart(user_id=current_user.id)
        session.add(cart)
        session.flush()

    # Step 3: Check existing cart item
    cart_item = session.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.variant_id == variant_id,
        )
    )

    current_quantity = cart_item.quantity if cart_item else 0
    requested_quantity = current_quantity + quantity

    if requested_quantity > variant.stock:
        raise HTTPException(
            400,
            f"Only {variant.stock} items available in stock"
        )

    # Step 4: Increase quantity or create item
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            variant_id=variant_id,
            quantity=quantity,
        )
        session.add(cart_item)

    session.commit()
    session.refresh(cart_item)

    return build_cart_item_response(cart_item)


def get_cart(session: Session, current_user):
    cart = session.scalar(
        select(Cart)
        .where(Cart.user_id == current_user.id)
        .options(
            #each chain loads a different relationship from the same product. otherwise,Each relationship needs its own loader path.
            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
            .selectinload(Product.images),

            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
            .selectinload(Product.variants),

            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
            .selectinload(Product.attributes),
        )
    )

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found",
        )

    # return cart
    return {
    "id": cart.id,
    "user_id": cart.user_id,
    "created_at": cart.created_at,
    "updated_at": cart.updated_at,
    "items": [
        {
            "id": item.id,
            "quantity": item.quantity,
            "is_available": item.is_available,

            "product_id": item.variant.product.id,
            "product_name": item.variant.product.name,
            "brand": item.variant.product.brand,

            "variant_id": item.variant.id,
            "price": item.variant.price,
            "color": item.variant.color,
            "size": item.variant.size,
            "stock": item.variant.stock,

            "images": item.variant.product.images,
        }
        for item in cart.items
    ],
}

# alternative
# product_loader = (
#     selectinload(Cart.items)
#     .selectinload(CartItem.variant)
#     .selectinload(ProductVariant.product)
# )

# cart = session.scalar(
#     select(Cart)
#     .where(Cart.user_id == current_user.id)
#     .options(
#         product_loader.selectinload(Product.images),
#         product_loader.selectinload(Product.variants),
#         product_loader.selectinload(Product.attributes),
#     )
# )


# No, you cannot write:
# selectinload(Cart.items)
#             .selectinload(CartItem.variant)
#             .selectinload(ProductVariant.product)
#             .selectinload(Product.images),

#             .selectinload(Product.variants),
#             .selectinload(Product.attributes),
#         )

# The second chain starts from Product, but Product is not the root entity of your query (Cart).

def update_cart_item(
    item_id: int,
    quantity: int,
    session: Session,
    current_user,
):
    cart_item = session.scalar(
        select(CartItem)
        .join(CartItem.cart)
        .join(CartItem.variant)
        .join(ProductVariant.product)
        .where(
            CartItem.id == item_id,
            Cart.user_id == current_user.id,
            Product.status == "active",
            Product.is_deleted.is_(False),
        )
        .options(selectinload(CartItem.variant))
    )

    if not cart_item:
        raise HTTPException(404, "Cart item not found or product unavailable")




    variant = cart_item.variant

    if quantity > variant.stock:
        raise HTTPException(
            400,
            f"Only {variant.stock} items available in stock",
        )

    cart_item.quantity = quantity

    session.commit()
    session.refresh(cart_item)

    return build_cart_item_response(cart_item)



def remove_cart_item(
    item_id: int,
    session: Session,
    current_user,
):
    cart_item = session.scalar(
        select(CartItem)
        .join(CartItem.cart)
        .where(
            CartItem.id == item_id,
            Cart.user_id == current_user.id,
        )
    )

    if not cart_item:
        raise HTTPException(404, "Cart item not found")

    session.delete(cart_item)
    session.commit()

    return {"message": "Cart item removed successfully"}




def clear_cart(session: Session, current_user):
    cart = session.scalar(
        select(Cart).where(Cart.user_id == current_user.id)
    )

    if not cart:
        raise HTTPException(404, "Cart not found")

    cart.items.clear()

    session.commit()

    return {"message": "Cart cleared successfully"}





        