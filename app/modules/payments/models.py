from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Integer,
    String,
    ForeignKey,
    DateTime,
    func,
    JSON,
    Boolean,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from sqlalchemy import Enum as SQLAlchemyEnum
from app.modules.payments.enums import PaymentStatus
from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    String,
    Numeric,
    Boolean,
    JSON,
)
from app.core.mixins import TimestampMixin


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False,
        unique=True,
    )

    gateway_order_id = Column(
        String(100),
        nullable=False,
        unique=True,
    )

    gateway_payment_id = Column(
        String(100),
        nullable=True,
        unique=True,
    )

    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(10), nullable=False, default="INR")

    status = Column(
        SQLAlchemyEnum(PaymentStatus, name="payment_status"),
        nullable=False,
        default=PaymentStatus.PENDING,
    )

    order = relationship("Order", back_populates="payment")


class WebhookEvent(Base, TimestampMixin):
    __tablename__ = "webhook_events"

    id = Column(Integer, primary_key=True, index=True)

    event_id = Column(
        String(150),
        nullable=False,
        unique=True,
    )

    event_type = Column(String(100), nullable=False)

    payload = Column(JSON, nullable=False)

    is_processed = Column(Boolean, default=False, nullable=False)