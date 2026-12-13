
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.cart.models import Cart, CartItem
from app.modules.orders.models import Order, OrderItem
from app.modules.orders.enums import OrderStatus, PaymentStatus
from app.modules.products.models import ProductVariant


def create_order(data, session: Session, current_user):
    try:
        # 1. Validate selected cart item IDs
        requested_ids = data.cart_item_ids

        if not requested_ids:
            raise ValueError("Select at least one cart item")

        if len(requested_ids) != len(set(requested_ids)):
            raise ValueError("Duplicate cart item IDs are not allowed")

        # 2. Fetch selected items belonging to this user
        cart_items = session.scalars(
            select(CartItem)
            .join(CartItem.cart)
            .where(
                Cart.user_id == current_user.id,
                CartItem.id.in_(requested_ids),
            )
            .options(
                selectinload(CartItem.variant)
                .selectinload(ProductVariant.product)
            )
            .with_for_update(of=CartItem)
        ).all()

        if len(cart_items) != len(requested_ids):
            raise ValueError(
                "One or more selected cart items are unavailable"
            )

        # 3. Validate products and calculate total
        total_amount = Decimal("0.00")
        order_items = []

        for cart_item in cart_items:
            variant = cart_item.variant

            if not variant or not variant.product:
                raise ValueError("Selected product is unavailable")

            product = variant.product

            if product.status != "active" or product.is_deleted:
                raise ValueError(
                    f"{product.name} is not available"
                )

            if cart_item.quantity <= 0:
                raise ValueError("Invalid cart item quantity")

            if variant.stock < cart_item.quantity:
                raise ValueError(
                    f"Insufficient stock for {product.name}"
                )

            # 4. Calculate subtotal using database price
            subtotal = variant.price * cart_item.quantity
            total_amount += subtotal

            # 5. Create order item snapshot
            variant_details = ", ".join(
                value
                for value in [variant.color, variant.size]
                if value
            ) or None

            order_items.append(
                OrderItem(
                    cart_item_id=cart_item.id,
                    product_id=product.id,
                    variant_id=variant.id,
                    product_name=product.name,
                    variant_details=variant_details,
                    quantity=cart_item.quantity,
                    unit_price=variant.price,
                )
            )

        # 6. Create order
        order = Order(
            user_id=current_user.id,
            total_amount=total_amount,
            status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING,
            items=order_items,
        )

        session.add(order)
        session.commit()
        session.refresh(order)

        return order

    except Exception:
        session.rollback()
        raise


def cancel_order(order_id: int, session: Session, current_user):
    try:
        order = session.scalar(
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == current_user.id,
            )
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found")

        if order.status == OrderStatus.CANCELLED:
            raise ValueError("Order is already cancelled")

        if order.payment_status == PaymentStatus.PAID:
            raise ValueError(
                "Paid orders cannot be cancelled without refund processing"
            )

        order.status = OrderStatus.CANCELLED

        session.commit()
        session.refresh(order)

        return order

    except Exception:
        session.rollback()
        raise
