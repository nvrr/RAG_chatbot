
import os
import json
import hmac
import hashlib
import razorpay

from sqlalchemy import select, update, delete
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError

from app.modules.orders.models import Order
from app.modules.orders.enums import (
    OrderStatus,
    PaymentStatus as OrderPaymentStatus,
)
from app.modules.payments.models import Payment, WebhookEvent
from app.modules.payments.enums import PaymentStatus
from app.modules.products.models import ProductVariant
from app.modules.cart.models import CartItem
from dotenv import load_dotenv

load_dotenv()

def get_razorpay_client():
    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")

    if not key_id or not key_secret:
        raise RuntimeError("Razorpay credentials are missing")

    client = razorpay.Client(
        auth=(key_id, key_secret)
    )

    return client, key_id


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

        if order.status != OrderStatus.PENDING:
            raise ValueError("Order is not available for payment")

        if order.payment_status != OrderPaymentStatus.PENDING:
            raise ValueError("Order payment is not pending")

        payment = session.scalar(
            select(Payment).where(
                Payment.order_id == order.id
            )
        )

        client, key_id = get_razorpay_client()

        if payment:
            return {
                "payment": payment,
                "key_id": key_id,
            }

        amount_in_paise = int(order.total_amount * 100)

        razorpay_order = client.order.create(
            data={
                "amount": amount_in_paise,
                "currency": "INR",
                "receipt": f"order_{order.id}",
            }
        )

        payment = Payment(
            order_id=order.id,
            gateway_order_id=razorpay_order["id"],
            amount=order.total_amount,
            currency="INR",
            status=PaymentStatus.PENDING,
        )

        session.add(payment)
        session.commit()
        session.refresh(payment)

        return {
            "payment": payment,
            "key_id": key_id,
        }

    except Exception:
        session.rollback()
        raise


def process_captured_payment(
    gateway_payment,
    session: Session,
):
    """
    Common payment-success logic for browser verification and webhooks.
    Does not commit. The caller manages the transaction.
    """

    payment = session.scalar(
        select(Payment)
        .where(
            Payment.gateway_order_id == gateway_payment["order_id"]
        )
        .with_for_update()
    )

    if not payment:
        raise ValueError("Payment record not found")

    order = session.scalar(
        select(Order)
        .where(Order.id == payment.order_id)
        .options(selectinload(Order.items))
        .with_for_update()
    )

    if not order:
        raise ValueError("Order not found")

    # Validate gateway payment details
    if gateway_payment["order_id"] != payment.gateway_order_id:
        raise ValueError("Payment order ID does not match")

    if gateway_payment["amount"] != int(payment.amount * 100):
        raise ValueError("Payment amount does not match")

    if gateway_payment["currency"] != payment.currency:
        raise ValueError("Payment currency does not match")

    if gateway_payment["status"] != "captured":
        raise ValueError("Payment has not been captured")

    gateway_payment_id = gateway_payment["id"]

    # Prevent processing the same successful payment twice
    if order.payment_status == OrderPaymentStatus.PAID:
        if payment.gateway_payment_id == gateway_payment_id:
            return order, order.status == OrderStatus.CONFIRMED

        raise ValueError("Order has already been paid")

    # Record captured payment
    payment.gateway_payment_id = gateway_payment_id
    payment.status = PaymentStatus.SUCCESS

    order.payment_status = OrderPaymentStatus.PAID

    # A cancelled order cannot be fulfilled.
    # Payment remains recorded as captured for manual resolution.
    if order.status == OrderStatus.CANCELLED:
        return order, False

    # Deduct all stock atomically.
    # If any item fails, all stock updates in this savepoint are rolled back.
    stock_available = True

    try:
        with session.begin_nested():

            for item in order.items:

                if not item.variant_id:
                    raise ValueError("Product variant is unavailable")

                result = session.execute(
                    update(ProductVariant)
                    .where(
                        ProductVariant.id == item.variant_id,
                        ProductVariant.stock >= item.quantity,
                    )
                    .values(
                        stock=ProductVariant.stock - item.quantity
                    )
                )

                if result.rowcount != 1:
                    raise ValueError(
                        f"Insufficient stock for {item.product_name}"
                    )

    except ValueError:
        stock_available = False

    if not stock_available:
        # Payment was captured, but order cannot be fulfilled.
        # Keep payment as paid for manual resolution.
        order.status = OrderStatus.FAILED

        return order, False

    # Stock deduction succeeded
    order.status = OrderStatus.CONFIRMED

    # Remove only cart items purchased in this order
    cart_item_ids = [
        item.cart_item_id
        for item in order.items
        if item.cart_item_id is not None
    ]

    if cart_item_ids:
        session.execute(
            delete(CartItem).where(
                CartItem.id.in_(cart_item_ids)
            )
        )

    return order, True


def verify_payment(
    data,
    session: Session,
    current_user,
):
    try:
        payment = session.scalar(
            select(Payment)
            .where(
                Payment.gateway_order_id == data.razorpay_order_id
            )
            .with_for_update()
        )

        if not payment:
            raise ValueError("Payment not found")

        order = session.scalar(
            select(Order).where(
                Order.id == payment.order_id,
                Order.user_id == current_user.id,
            )
        )

        if not order:
            raise ValueError("Order not found")

        client, _ = get_razorpay_client()

        # Verify Razorpay Checkout signature
        client.utility.verify_payment_signature({
            "razorpay_order_id": payment.gateway_order_id,
            "razorpay_payment_id": data.razorpay_payment_id,
            "razorpay_signature": data.razorpay_signature,
        })

        # Fetch actual payment details from Razorpay
        gateway_payment = client.payment.fetch(
            data.razorpay_payment_id
        )

        if gateway_payment["order_id"] != payment.gateway_order_id:
            raise ValueError("Payment does not belong to this order")

        order, stock_available = process_captured_payment(
            gateway_payment=gateway_payment,
            session=session,
        )

        session.commit()
        session.refresh(order)

        message = (
            "Payment verified successfully"
            if stock_available
            else "Payment captured, but stock is unavailable. Manual resolution is required."
        )

        return {
            "order": order,
            "message": message,
        }

    except Exception:
        session.rollback()
        raise



def process_failed_payment(
    gateway_payment,
    session: Session,
):
    payment = session.scalar(
        select(Payment)
        .where(
            Payment.gateway_order_id == gateway_payment["order_id"]
        )
        .with_for_update()
    )

    if not payment:
        raise ValueError("Payment record not found")

    order = session.scalar(
        select(Order)
        .where(Order.id == payment.order_id)
        .with_for_update()
    )

    if not order:
        raise ValueError("Order not found")

    if gateway_payment["status"] != "failed":
        raise ValueError("Payment is not in failed status")

    # Don't overwrite an already captured payment
    if order.payment_status == OrderPaymentStatus.PAID:
        return

    # Don't change cancelled orders
    if order.status == OrderStatus.CANCELLED:
        return

    # Only mark the payment as failed.
    # Keep the order pending so the customer can retry.
    payment.status = PaymentStatus.FAILED

    session.flush()




def process_razorpay_webhook(
    raw_body: bytes,
    signature: str,
    event_id: str,
    session: Session,
):
    try:
        print("start webhook")
        webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")

        if not webhook_secret:
            raise RuntimeError("Razorpay webhook secret is missing")

        # Verify webhook signature
        expected_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature):
            raise ValueError("Invalid webhook signature")

        payload = json.loads(raw_body)
        event_type = payload.get("event")

        if not event_type:
            raise ValueError("Invalid webhook event")

        # Save event ID to prevent duplicate processing
        webhook_event = WebhookEvent(
            event_id=event_id,
            event_type=event_type,
            payload=payload,
            is_processed=False,
        )

        session.add(webhook_event)
        session.flush()

        payment_entity = (
            payload.get("payload", {})
            .get("payment", {})
            .get("entity")
        )

        if event_type == "payment.captured":

            if not payment_entity:
                raise ValueError("Payment data missing from webhook")

            process_captured_payment(
                gateway_payment=payment_entity,
                session=session,
            )

        elif event_type == "payment.failed":

            if not payment_entity:
                raise ValueError("Payment data missing from webhook")

            print("failed before webhook")

            process_failed_payment(
                gateway_payment=payment_entity,
                session=session,
            )

        # Mark event processed
        webhook_event.is_processed = True

        session.commit()
        print("end webhook")

        return {
            "message": "Webhook processed successfully"
        }
        
    except IntegrityError as exc:
        session.rollback()

        # Only treat duplicate event_id as a duplicate webhook.
        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "webhook_events_event_id_key":
            return {
                "message": "Duplicate webhook ignored"
            }

        raise

    except Exception:
        session.rollback()
        raise
