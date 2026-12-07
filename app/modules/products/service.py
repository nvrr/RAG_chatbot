from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.products.models import (
    Category,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttribute,
)
from app.modules.products.schemas import CategoryUpdateRequest, ProductCreateRequest
from app.modules.products.schemas import CategoryCreateRequest




def create_product(
    data: ProductCreateRequest,
    session: Session,
    current_user,
):
    # 1. Check whether category exists
    category = session.scalar(
        select(Category).where(Category.id == data.category_id)
    )

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    try:
        # 2. Create product
        product = Product(
            name=data.name,
            description=data.description,
            brand=data.brand,
            category_id=data.category_id,
            created_by_id=current_user.id,
            updated_by_id=current_user.id,
        )

        session.add(product)
        session.flush()

        # 3. Add images
        for image in data.images:
            product.images.append(
                ProductImage(
                    image_url=image.image_url,
                    is_primary=image.is_primary,
                )
            )

        # 4. Add variants
        for variant in data.variants:
            product.variants.append(
                ProductVariant(
                    price=variant.price,
                    color=variant.color,
                    size=variant.size,
                    stock=variant.stock,
                )
            )

        # 5. Add attributes
        for attribute in data.attributes:
            product.attributes.append(
                ProductAttribute(
                    attribute_name=attribute.attribute_name,
                    attribute_value=attribute.attribute_value,
                )
            )

        # 6. Commit everything
        session.commit()
        session.refresh(product)

        return product

    except Exception:
        session.rollback()
        raise

from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload


def get_products(
    session: Session,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    category_id: int | None = None,
    product_status: str | None = None,
):
    query = select(Product)

    # Search by name or brand
    if search:
        query = query.where(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.brand.ilike(f"%{search}%"),
            )
        )

    # Filter by category
    if category_id is not None:
        query = query.where(Product.category_id == category_id)

    # Filter by status
    if product_status:
        query = query.where(Product.status == product_status)

    # Count matching products
    total = session.scalar(
        select(func.count()).select_from(query.subquery())
    )

    # Fetch products with related data
    products = session.scalars(
        query.options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
        )
        .order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": products,
    }

# ==========================Category=================
def create_category(
    data: CategoryCreateRequest,
    session: Session,
    current_user,
):
    # Check parent category if provided
    if data.parent_id is not None:
        parent = session.scalar(
            select(Category).where(Category.id == data.parent_id)
        )

        if not parent:
            raise HTTPException(
                status_code=404,
                detail="Parent category not found",
            )

    category = Category(
    name=data.name,
    parent_id=data.parent_id,
    created_by_id=current_user.id,
    updated_by_id=current_user.id,
)

    session.add(category)
    session.commit()
    session.refresh(category)

    return category

def get_categories(session: Session):
    categories = session.scalars(
        select(Category).order_by(Category.id)
    ).all()

    return categories   

def get_category_by_id(category_id: int, session: Session):
    category = session.scalar(
        select(Category).where(Category.id == category_id)
    )

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found",
        )

    return category

def update_category(
    category_id: int,
    data: CategoryUpdateRequest,
    session: Session,
    current_user,
):
    category = session.get(Category, category_id)

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    # Validate parent category if parent_id is supplied
    if "parent_id" in update_data:
        parent_id = update_data["parent_id"]

        if parent_id is not None:
            if parent_id == category_id:
                raise HTTPException(
                    status_code=400,
                    detail="A category cannot be its own parent",
                )

            parent = session.get(Category, parent_id)

            if not parent:
                raise HTTPException(
                    status_code=404,
                    detail="Parent category not found",
                )



            # Prevent assigning a descendant as the parent
            # step:1
            descendants = (
                select(Category.id)
                .where(Category.parent_id == category_id) #  (find  if categoryid is parent of any categories)
                .cte(name="category_descendants", recursive=True)
            ) 
        #    step:2
            descendants = descendants.union_all(
                select(Category.id).join(
                    descendants,
                    Category.parent_id == descendants.c.id,
                )
            )
            # step:3
            is_descendant = session.scalar(
                select(descendants.c.id)
                .where(descendants.c.id == parent_id)
                .limit(1)
            )

            if is_descendant:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot move a category under its own descendant",
                )

    for field, value in update_data.items():
        setattr(category, field, value)

    category.updated_by_id = current_user.id

    session.commit()
    session.refresh(category)

    return category

# descendants above 
# Our database:
# id	name	      parent_id
# 1	Electronics	    NULL
# 2	Mobiles	        1
# 3	Smartphones	    2
# 4	iPhone	        3
# 5	Laptops       	1
# 6,7,8;;;;;;; and so on.......

# Step 1: Finds direct children (2, 5). It builds the recursive CTE but doesn't execute it yet.
# Step 2: Finds children of 2 and 5 (3), then children of 3 (4), and continues until no children remain.
# Step 3: Checks whether the requested parent_id exists in the final descendants.


def delete_category(category_id: int, session: Session):
    category = session.get(Category, category_id)

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found",
        )

    # Check whether category has child categories
    has_children = session.scalar(
        select(Category.id)
        .where(Category.parent_id == category_id)
        .limit(1)
    )

    if has_children:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete category with child categories",
        )

    # Check whether products use this category
    has_products = session.scalar(
        select(Product.id)
        .where(Product.category_id == category_id)
        .limit(1)
    )

    if has_products:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete category assigned to products",
        )

    session.delete(category)
    session.commit()

    return {"message": "Category deleted successfully"}
         
# =============================Category---END--



