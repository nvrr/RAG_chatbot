from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.modules.products.schemas import ProductImageResponse 

class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    variant_id: int
    quantity: int
    created_at: datetime
    is_available: bool
    variant: ProductVariantResponse


class CartItemDetailsResponse(BaseModel):
    id: int
    quantity: int
    is_available: bool

    product_id: int
    product_name: str
    brand: str | None

    variant_id: int
    price: Decimal
    color: str | None
    size: str | None
    stock: int

    images: list[ProductImageResponse]




class CartResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    items: list[CartItemDetailsResponse]


class CartProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    brand: str | None
    images: list[ProductImageResponse]

class ProductVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    price: Decimal
    color: str | None
    size: str | None
    stock: int
    product: CartProductResponse

class AddToCartRequest(BaseModel):
    variant_id: int
    quantity: int = Field(default=1, gt=0)

class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(gt=0)


class CartMessageResponse(BaseModel):
    message: str
    

