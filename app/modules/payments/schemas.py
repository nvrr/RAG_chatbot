
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.payments.enums import PaymentStatus


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    gateway_order_id: str
    gateway_payment_id: str | None
    amount: Decimal
    currency: str
    status: PaymentStatus


class PaymentCheckoutResponse(BaseModel):
    id: int
    order_id: int
    gateway_order_id: str
    amount: Decimal
    currency: str
    status: PaymentStatus
    key_id: str


class PaymentVerifyRequest(BaseModel):
    razorpay_payment_id: str = Field(min_length=1)
    razorpay_order_id: str = Field(min_length=1)
    razorpay_signature: str = Field(min_length=1)


class PaymentVerifyResponse(BaseModel):
    message: str
    order_id: int
    order_status: str
    payment_status: str
