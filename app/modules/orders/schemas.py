


from datetime import datetime
from decimal import Decimal
from pydantic import field_validator

from pydantic import BaseModel, ConfigDict, Field


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int | None
    variant_id: int | None

    product_name: str
    brand: str | None
    product_image: str | None
    category_name: str | None

    color: str | None
    size: str | None

    unit_price: Decimal
    quantity: int
    subtotal: Decimal

class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    total_amount: Decimal
    status: str
    payment_status: str
    created_at: datetime
    items: list[OrderItemResponse]


class OrderMessageResponse(BaseModel):
    message: str


class CheckoutRequest(BaseModel):
    cart_item_ids: list[int] = Field(min_length=1)

    @field_validator("cart_item_ids")
    @classmethod
    def validate_cart_item_ids(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Duplicate cart item IDs are not allowed")
        return value


class PaymentOrderResponse(BaseModel):
    order_id: int
    gateway_order_id: str
    amount: int
    currency: str
    key_id: str

class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str






