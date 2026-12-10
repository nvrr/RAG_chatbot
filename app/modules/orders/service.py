
import json
import hmac
import hashlib
import os


from datetime import datetime, timedelta, timezone
from decimal import Decimal

import razorpay
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.modules.cart.models import Cart, CartItem
from app.modules.orders.schemas import VerifyPaymentRequest
from app.modules.products.models import Product, ProductVariant
from app.modules.orders.models import (
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
    ReservationStatus,
)
from app.config.payment import razorpay_client



def checkout(
    data,
    session: Session,
    current_user,
):
    try:
        # Step 1: Fetch selected cart items belonging to this user
        cart_items = session.scalars(
            select(CartItem)
            .join(CartItem.cart)
            .where(
                Cart.user_id == current_user.id,
                CartItem.id.in_(data.cart_item_ids),
            )
            .options(
                selectinload(CartItem.variant)
                .selectinload(ProductVariant.product)
                .selectinload(Product.images),

                selectinload(CartItem.variant)
                .selectinload(ProductVariant.product)
                .selectinload(Product.category),
            )
            .with_for_update(of=CartItem)
        ).all()

        if len(cart_items) != len(data.cart_item_ids):
            raise ValueError(
                "One or more selected cart items are unavailable"
            )

        total_amount = Decimal("0.00")
        order_items = []

        # Step 2: Validate products and reserve stock
        for item in cart_items:

            variant = item.variant
            product = variant.product

            if product.status != "active" or product.is_deleted:
                raise ValueError(
                    f"{product.name} is not available"
                )

            # Reserve stock atomically
            result = session.execute(
                update(ProductVariant)
                .where(
                    ProductVariant.id == variant.id,
                    (
                        ProductVariant.stock
                        - ProductVariant.reserved_stock
                    ) >= item.quantity,
                )
                .values(
                    reserved_stock=(
                        ProductVariant.reserved_stock
                        + item.quantity
                    )
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount != 1:
                raise ValueError(
                    f"Insufficient available stock for {product.name}"
                )

            # Step 3: Calculate price using database price
            subtotal = variant.price * item.quantity
            total_amount += subtotal

            # Step 4: Get primary product image
            primary_image = next(
                (
                    image.image_url
                    for image in product.images
                    if image.is_primary
                ),
                None,
            )

            # Step 5: Create product snapshot
            order_items.append(
                OrderItem(
                    product_id=product.id,
                    variant_id=variant.id,
                    product_name=product.name,
                    brand=product.brand,
                    product_image=primary_image,
                    category_name=(
                        product.category.name
                        if product.category else None
                    ),
                    color=variant.color,
                    size=variant.size,
                    unit_price=variant.price,
                    quantity=item.quantity,
                )
            )

        # Step 6: Create order
        order = Order(
            user_id=current_user.id,
            total_amount=total_amount,
            status=OrderStatus.PENDING.value,
            payment_status=PaymentStatus.PENDING.value,
            reservation_expires_at=(
                datetime.now(timezone.utc)
                + timedelta(minutes=10)
            ),
            items=order_items,
        )

        session.add(order)
        session.flush()

        # Step 7: Remove only selected items from cart
        for item in cart_items:
            session.delete(item)

        # Step 8: Commit everything together
        order_id = order.id

        session.commit()

        # Step 9: Fetch order with its items
        created_order = session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
        )

        return created_order

    except Exception:
        session.rollback()
        raise

def get_order_by_id(
    order_id: int,
    session: Session,
    current_user,
):
    order = session.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == current_user.id,
        )
        .options(
            selectinload(Order.items)
        )
    )

    if not order:
        raise ValueError("Order not found")

    return order

def get_all_orders(
    session: Session,
    current_user,
):
    orders = session.scalars(
        select(Order)
        .where(Order.user_id == current_user.id)
        .options(
            selectinload(Order.items)
        )
        .order_by(Order.created_at.desc())
    ).all()

    return orders



def cancel_order(
    order_id: int,
    session: Session,
    current_user,
):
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

        if order.status in [
            OrderStatus.SHIPPED.value,
            OrderStatus.DELIVERED.value,
            OrderStatus.CANCELLED.value,
        ]:
            raise ValueError("This order cannot be cancelled")

        # Release reserved stock
        if order.reservation_status == "active":
            for item in order.items:
                if item.variant_id is not None:
                    session.execute(
                        update(ProductVariant)
                        .where(
                            ProductVariant.id == item.variant_id,
                        )
                        .values(
                            reserved_stock=(
                                ProductVariant.reserved_stock
                                - item.quantity
                            )
                        )
                    )

            order.reservation_status = "released"

        order.status = OrderStatus.CANCELLED.value

        session.commit()
        return order

    except Exception:
        session.rollback()
        raise


# =================================

def confirm_payment(
    order_id: int,
    session: Session,
    current_user,
    payment_id,
):
    try:
        order = session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found")

        # Prevent duplicate payment processing
        if order.payment_status == PaymentStatus.PAID.value:
            return order

        if order.reservation_status != ReservationStatus.ACTIVE.value:
            raise ValueError("Stock reservation is no longer active")

        for item in order.items:
            if item.variant_id is None:
                continue

            result = session.execute(
                update(ProductVariant)
                .where(
                    ProductVariant.id == item.variant_id,
                    ProductVariant.reserved_stock >= item.quantity,
                    ProductVariant.stock >= item.quantity,
                )
                .values(
                    stock=ProductVariant.stock - item.quantity,
                    reserved_stock=(
                        ProductVariant.reserved_stock - item.quantity
                    ),
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount != 1:
                raise ValueError("Unable to update reserved stock")

        order.payment_status = PaymentStatus.PAID.value
        order.status = OrderStatus.CONFIRMED.value
        order.reservation_status = ReservationStatus.CONSUMED.value

        order.gateway_payment_id = payment_id
        order.payment_status = PaymentStatus.PAID.value
        order.status = OrderStatus.CONFIRMED.value
        order.reservation_status = ReservationStatus.CONSUMED.value

        session.commit()
        return order

    except Exception:
        session.rollback()
        raise





def fail_payment(
    order_id: int,
    session: Session,
):
    try:
        order = session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found")

        # Prevent duplicate processing
        if order.reservation_status == ReservationStatus.RELEASED.value:
            return order

        if order.reservation_status != ReservationStatus.ACTIVE.value:
            raise ValueError("Reservation cannot be released")

        for item in order.items:
            if item.variant_id is None:
                continue

            result = session.execute(
                update(ProductVariant)
                .where(
                    ProductVariant.id == item.variant_id,
                    ProductVariant.reserved_stock >= item.quantity,
                )
                .values(
                    reserved_stock=(
                        ProductVariant.reserved_stock - item.quantity
                    )
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount != 1:
                raise ValueError("Unable to release reserved stock")

        order.reservation_status = ReservationStatus.RELEASED.value
        order.payment_status = PaymentStatus.FAILED.value
        order.status = OrderStatus.CANCELLED.value

        session.commit()
        return order

    except Exception:
        session.rollback()
        raise

# ====================================================================================

def create_payment_order(
    order_id: int,
    session: Session,
    current_user,
):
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

        if order.payment_status not in [
            PaymentStatus.PENDING.value,
            PaymentStatus.FAILED.value,
        ]:
            raise ValueError("Payment cannot be initiated")

        if order.reservation_status != ReservationStatus.ACTIVE.value:
            raise ValueError("Stock reservation is not active")

        if order.reservation_expires_at <= datetime.now(timezone.utc):
            raise ValueError("Stock reservation has expired")

        # Prevent duplicate Razorpay order creation
        if order.gateway_order_id:
            return {
                "order_id": order.id,
                "gateway_order_id": order.gateway_order_id,
                "amount": int(order.total_amount * 100),
                "currency": "INR",
                "key_id": os.getenv("RAZORPAY_KEY_ID"),
            }

        # Convert rupees into paise
        amount = int(order.total_amount * 100)

        # Create order in Razorpay
        gateway_order = razorpay_client.order.create({
            "amount": amount,
            "currency": "INR",
            "receipt": f"order_{order.id}",
        })

        # Save Razorpay order ID in our database
        order.gateway_order_id = gateway_order["id"]
        order.payment_status = PaymentStatus.PROCESSING.value

        session.commit()

        return {
            "order_id": order.id,
            "gateway_order_id": gateway_order["id"],
            "amount": amount,
            "currency": "INR",
            "key_id": os.getenv("RAZORPAY_KEY_ID"),
        }

    except Exception:
        session.rollback()
        raise


# ==============================================================


def verify_payment(
    order_id: int,
    data: VerifyPaymentRequest,
    session: Session,
    current_user,
):
    # Step 1: Find the user's order
    order = session.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == current_user.id,
        )
    )

    if not order:
        raise ValueError("Order not found")

    # Step 2: Check Razorpay order ID
    if order.gateway_order_id != data.razorpay_order_id:
        raise ValueError("Invalid Razorpay order ID")

    # Step 3: Check if already paid
    if order.payment_status == PaymentStatus.PAID.value:
        if order.gateway_payment_id == data.razorpay_payment_id:
            return order

        raise ValueError("Order is already paid")

    # Step 4: Verify Razorpay signature
    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": data.razorpay_order_id,
            "razorpay_payment_id": data.razorpay_payment_id,
            "razorpay_signature": data.razorpay_signature,
        })
    except razorpay.errors.SignatureVerificationError:
        raise ValueError("Invalid payment signature")

    # Step 5: Fetch payment directly from Razorpay
    payment = razorpay_client.payment.fetch(
        data.razorpay_payment_id
    )

    # Step 6: Verify payment details
    expected_amount = int(order.total_amount * 100)

    if payment["order_id"] != order.gateway_order_id:
        raise ValueError("Payment order ID mismatch")

    if payment["amount"] != expected_amount:
        raise ValueError("Payment amount mismatch")

    if payment["currency"] != "INR":
        raise ValueError("Invalid payment currency")

    if payment["status"] != "captured":
        raise ValueError("Payment has not been captured yet")

    # Step 7: Update stock and order
    return confirm_payment(
        order_id,
        session,
        current_user,
        data.razorpay_payment_id,
    )




import json
import hmac
import hashlib
import os

from decimal import Decimal
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.orders.models import (
    Order,
    OrderStatus,
    PaymentStatus,
    ReservationStatus,
)
from app.modules.products.models import ProductVariant


def verify_webhook_signature(
    raw_body: bytes,
    signature: str,
) -> bool:
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")

    if not secret:
        raise RuntimeError("Razorpay webhook secret is not configured")

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)


def process_razorpay_webhook(
    raw_body: bytes,
    signature: str,
    session: Session,
):
    # Step 1: Verify webhook authenticity
    if not verify_webhook_signature(raw_body, signature):
        raise ValueError("Invalid webhook signature")

    # Step 2: Parse JSON only after signature verification
    payload = json.loads(raw_body)

    event = payload.get("event")
    payment = payload.get("payload", {}).get("payment", {}).get("entity")

    if not payment:
        raise ValueError("Invalid payment payload")

    # Step 3: Handle captured payment
    if event == "payment.captured":
        order = session.scalar(
            select(Order)
            .where(Order.gateway_order_id == payment["order_id"])
            .options(selectinload(Order.items))
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found")

        # Idempotency: duplicate webhook should not consume stock twice
        if order.payment_status == PaymentStatus.PAID.value:
            if order.gateway_payment_id == payment["id"]:
                return {"message": "Payment already processed"}

            raise ValueError("Order already paid with another payment")

        # Verify payment amount and currency
        expected_amount = int(order.total_amount * 100)

        if payment["amount"] != expected_amount:
            raise ValueError("Payment amount mismatch")

        if payment["currency"] != "INR":
            raise ValueError("Payment currency mismatch")

        if payment["status"] != "captured":
            raise ValueError("Payment is not captured")

        if order.reservation_status != ReservationStatus.ACTIVE.value:
            raise ValueError("Order reservation is not active")

        # Step 4: Consume reserved stock
        for item in order.items:
            if item.variant_id is None:
                raise ValueError("Order variant is unavailable")

            result = session.execute(
                update(ProductVariant)
                .where(
                    ProductVariant.id == item.variant_id,
                    ProductVariant.stock >= item.quantity,
                    ProductVariant.reserved_stock >= item.quantity,
                )
                .values(
                    stock=ProductVariant.stock - item.quantity,
                    reserved_stock=ProductVariant.reserved_stock - item.quantity,
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount != 1:
                raise ValueError("Unable to consume reserved stock")

        # Step 5: Update order
        order.gateway_payment_id = payment["id"]
        order.payment_status = PaymentStatus.PAID.value
        order.status = OrderStatus.CONFIRMED.value
        order.reservation_status = ReservationStatus.CONSUMED.value

        session.commit()

        return {"message": "Payment captured and order confirmed"}

    # Do not release stock on payment.failed here.
    # A later payment.captured event may still arrive.
    if event == "payment.failed":
        return {"message": "Payment failure event received"}

    return {"message": "Event ignored"}









