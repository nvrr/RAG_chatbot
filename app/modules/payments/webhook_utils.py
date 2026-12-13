import hashlib
import hmac
import json
import os

from app.modules.payments.enums import WebhookEventType


class WebhookSignatureError(Exception):
    pass


def verify_webhook_signature(raw_body: bytes, signature: str) -> None:
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not secret:
        raise RuntimeError("Webhook secret is not configured")

    expected = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        raise WebhookSignatureError("Invalid webhook signature")


def parse_webhook_payload(raw_body: bytes) -> dict:
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid webhook JSON")

    if not isinstance(payload, dict):
        raise ValueError("Invalid webhook payload")

    return payload


def get_webhook_event_type(payload: dict):
    try:
        return WebhookEventType(payload.get("event"))
    except (ValueError, TypeError):
        return None


def get_entity_data(payload: dict, entity_type: str) -> dict:
    root = payload.get("payload")
    if not isinstance(root, dict):
        raise ValueError("Webhook payload details are missing")

    entity_wrapper = root.get(entity_type)
    if not isinstance(entity_wrapper, dict):
        raise ValueError(f"{entity_type.capitalize()} details are missing")

    entity = entity_wrapper.get("entity")
    if not isinstance(entity, dict):
        raise ValueError(f"{entity_type.capitalize()} entity is invalid")

    return entity


def get_payment_data(payload: dict) -> dict:
    return get_entity_data(payload, "payment")


def get_refund_data(payload: dict) -> dict:
    return get_entity_data(payload, "refund")
