from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, ForeignKey,Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import (
    CheckConstraint,
    Index,
    UniqueConstraint,
    text,
)
from app.config.database import Base


# Reusable timestamps
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

class Category(TimestampMixin,Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer,
    primary_key=True,
    autoincrement=True,)

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True,
    )

    # Parent category
    parent: Mapped["Category | None"] = relationship(
        "Category",
        remote_side="Category.id",
        back_populates="children",
    )

    # Child categories
    children: Mapped[list["Category"]] = relationship(
        "Category",
        back_populates="parent",
    )

    products: Mapped[list["Product"]] = relationship(
    "Product",
    back_populates="category",
    )

    created_by_id: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True,
)

    updated_by_id: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True,
)

    __table_args__ = (
    CheckConstraint(
        "parent_id IS NULL OR parent_id != id", #A category cannot be its own parent.
        name="ck_category_not_own_parent",
    ),
    # Index(
    #     "uq_root_category_name",
    #     "name",
    #     unique=True,
    #     postgresql_where=text("parent_id IS NULL"),
    # ),
    )

# Top-level category names must be unique //Top-level categories cannot have duplicate names.
Index(
    "uq_root_category_name",
    Category.name,
    unique=True,
    postgresql_where=Category.parent_id.is_(None),
)

# Child names must be unique under the same parent
#Under the same parent, child category names must be unique. 
# Different parents can have children with the same name.
Index(
    "uq_child_category_name",
    Category.parent_id,
    Category.name,
    unique=True,
    postgresql_where=Category.parent_id.is_not(None),
) 




class Product(TimestampMixin,Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    brand: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft", #status field (draft, active, archived)
        nullable=False,
    )

    # Category relationship
    category: Mapped["Category"] = relationship(
        "Category",
        back_populates="products",
    )

    images: Mapped[list["ProductImage"]] = relationship(
    "ProductImage",
    back_populates="product",
    cascade="all, delete-orphan",
    )

    variants: Mapped[list["ProductVariant"]] = relationship(
    "ProductVariant",
    back_populates="product",
    cascade="all, delete-orphan",
    )

    attributes: Mapped[list["ProductAttribute"]] = relationship(
    "ProductAttribute",
    back_populates="product",
    cascade="all, delete-orphan",
    )

    created_by_id: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True,
    )

    updated_by_id: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True,
    )

    is_deleted: Mapped[bool] = mapped_column(
    Boolean,
    default=False,
    server_default=text("false"),
    nullable=False,
    )

    name_normalized: Mapped[str] = mapped_column(
    String(200),
    nullable=False,
        )

    brand_normalized: Mapped[str] = mapped_column(
    String(100),
    nullable=False,
    default="",
    server_default="",
        )

    __table_args__ = (
    UniqueConstraint(
        "name_normalized",
        "brand_normalized",
        name="uq_products_name_brand_normalized",
    ),
    )

    wishlists = relationship(
    "Wishlist",
    back_populates="product",
    )




    

class ProductImage(TimestampMixin,Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )

    image_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    is_primary: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
    )

    # Product relationship
    product: Mapped["Product"] = relationship(
        "Product",
        back_populates="images",
    )

#product can have multiple images, but only one image can be marked as primary.
    __table_args__ = (
    Index(
        "uq_product_primary_image",
        "product_id",
        unique=True,
        postgresql_where=text("is_primary IS TRUE"),
    ),
    )


class ProductVariant(TimestampMixin,Base):
    __tablename__ = "product_variants"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    color: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    size: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    stock: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    reserved_stock: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    # Product relationship
    product: Mapped["Product"] = relationship(
        "Product",
        back_populates="variants",
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_variant_price_nonnegative"),#Product variant price cannot be negative.
        CheckConstraint("stock >= 0", name="ck_variant_stock_nonnegative"),
        CheckConstraint(
            "reserved_stock >= 0 AND reserved_stock <= stock",
            name="ck_variant_reserved_stock",
        ),

        #The same product cannot have two variants with identical color and size combinations, including when color or size is NULL
        UniqueConstraint(
            "product_id",
            "color",
            "size",
            name="uq_product_variant_combination",
            postgresql_nulls_not_distinct=True,
        ),
    )

    cart_items = relationship(
        "CartItem",
        back_populates="variant"
    )




class ProductAttribute(TimestampMixin,Base):
    __tablename__ = "product_attributes"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )

    attribute_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    attribute_value: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Product relationship
    product: Mapped["Product"] = relationship(
        "Product",
        back_populates="attributes",
    )
#A product cannot have the same attribute name twice.
    __table_args__ = (
    UniqueConstraint(
        "product_id",
        "attribute_name",
        name="uq_product_attribute_name",
    ),
    )




