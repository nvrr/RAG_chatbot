from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = None
    brand: str | None = Field(default=None, max_length=100)
    category_id: int

    images: list[ProductImageRequest] = Field(default_factory=list)
    variants: list[ProductVariantRequest] = Field(min_length=1)
    attributes: list[ProductAttributeRequest] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_product_data(self):
        # Only one primary image
        primary_images = [
        image for image in self.images if image.is_primary
        ]

        if len(primary_images) > 1:
            raise ValueError("Only one primary image is allowed")

        # Unique color + size combinations
        combinations = [
            (variant.color, variant.size)
            for variant in self.variants
           ]

        if len(combinations) != len(set(combinations)):
            raise ValueError("Duplicate product variant combinations are not allowed")

        return self


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    brand: str | None = Field(default=None, max_length=100)
    category_id: int | None = None
    status: str | None = None

    images: list[ProductImageUpdateRequest] | None = None
    variants: list[ProductVariantUpdateRequest] | None = None
    attributes: list[ProductAttributeUpdateRequest] | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    brand: str | None
    category_id: int
    status: str

    images: list[ProductImageResponse]
    variants: list[ProductVariantResponse]
    attributes: list[ProductAttributeResponse]


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    parent_id: int | None = None


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    parent_id: int | None = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    parent_id: int | None    


class ProductImageRequest(BaseModel):
    image_url: str
    is_primary: bool = False

class ProductVariantRequest(BaseModel):
    price: Decimal = Field(gt=0)
    color: str | None = Field(default=None, max_length=50)
    size: str | None = Field(default=None, max_length=50)
    stock: int = Field(default=0, ge=0)

class ProductAttributeRequest(BaseModel):
    attribute_name: str = Field(min_length=1, max_length=100)
    attribute_value: str = Field(min_length=1, max_length=500)


class ProductImageUpdateRequest(BaseModel):
    id: int | None = None
    image_url: str
    is_primary: bool = False


class ProductVariantUpdateRequest(BaseModel):
    id: int | None = None
    price: Decimal = Field(gt=0)
    color: str | None = Field(default=None, max_length=50)
    size: str | None = Field(default=None, max_length=50)
    stock: int = Field(default=0, ge=0)


class ProductAttributeUpdateRequest(BaseModel):
    id: int | None = None
    attribute_name: str = Field(min_length=1, max_length=100)
    attribute_value: str = Field(min_length=1, max_length=500)
    
class ProductImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str
    is_primary: bool


class ProductVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    price: Decimal
    color: str | None
    size: str | None
    stock: int
    


class ProductAttributeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    attribute_name: str
    attribute_value: str


# ===================================
class BulkProductCreateRequest(BaseModel):
    products: list[ProductCreateRequest] = Field(
        min_length=1,
        max_length=100
    )


    
class BulkProductCreated(BaseModel):
    row: int
    name: str


class BulkProductRejected(BaseModel):
    row: int
    name: str | None = None
    reason: str


class BulkProductResponse(BaseModel):
    total: int
    created_count: int
    rejected_count: int
    created: list[BulkProductCreated]
    rejected: list[BulkProductRejected]