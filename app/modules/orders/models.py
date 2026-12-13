from sqlalchemy import (
    CheckConstraint,
    Column,
    Index,
    Integer,
    ForeignKey,
    String,
    Numeric,
)
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLAlchemyEnum

from app.config.database import Base
from app.core.mixins import TimestampMixin
from app.modules.orders.enums import OrderStatus, PaymentStatus


class Order(Base, TimestampMixin):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    total_amount = Column(Numeric(12, 2), nullable=False)

    status = Column(
        SQLAlchemyEnum(OrderStatus, name="order_status"),
        nullable=False,
        default=OrderStatus.PENDING,
    )

    payment_status = Column(
        SQLAlchemyEnum(PaymentStatus, name="order_payment_status"),
        nullable=False,
        default=PaymentStatus.PENDING,
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    payment = relationship(
        "Payment",
        back_populates="order",
        uselist=False,
    )




    

class OrderItem(Base):
    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_order_items_quantity_positive",
        ),
        Index("ix_order_items_order_id", "order_id"),
    )

    id = Column(Integer, primary_key=True, index=True)

    cart_item_id = Column(
    Integer,
    ForeignKey("cart_items.id", ondelete="SET NULL"),
    nullable=True,
    index=True,
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )

    variant_id = Column(
        Integer,
        ForeignKey("product_variants.id", ondelete="SET NULL"),
        nullable=True,
    )

    product_name = Column(String(255), nullable=False)
    variant_details = Column(String(255), nullable=True)

    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)

    order = relationship("Order", back_populates="items")