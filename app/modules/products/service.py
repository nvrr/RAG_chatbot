from math import ceil
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, Request, UploadFile, status
from sqlalchemy import select, func, or_, tuple_
from sqlalchemy.orm import selectinload
from sqlalchemy.orm import Session

from app.core.pagination import offset_pagination
from app.modules.products.excel_utils import build_products_data, read_excel_file, validate_excel_products
from app.modules.products.models import (
    Category,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttribute,
)
from app.modules.products.schemas import BulkProductCreateRequest, CategoryUpdateRequest, ProductCreateRequest, ProductUpdateRequest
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
            brand=data.brand,
            name_normalized=normalize_product_value(data.name),
            brand_normalized=normalize_product_value(data.brand),
            description=data.description,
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


def get_products(
    session: Session,
    request: Request,
    offset: int = 0,
    limit: int = 20,
    search: str | None = None,
    category_id: int | None = None,
    product_status: str | None = None,
):
    query = select(Product).where(
        Product.is_deleted == False
    )

    if search:
        query = query.where(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.brand.ilike(f"%{search}%"),
            )
        )

    if category_id is not None:
        query = query.where(Product.category_id == category_id)

    if product_status:
        query = query.where(Product.status == product_status)

    query = query.options(
        selectinload(Product.images),
        selectinload(Product.variants),
        selectinload(Product.attributes),
    ).order_by(Product.id.desc())

    return offset_pagination(
        session=session,
        query=query,
        request=request,
        offset=offset,
        limit=limit,
    )


# normalize_product_value makes these equivalent:
# - "Samsung Galaxy S25"
# - " samsung galaxy s25 "
# - "SAMSUNG GALAXY S25"

def normalize_product_value(value: str | None) -> str:
    return " ".join((value or "").casefold().split())


def bulk_create_products(
    data: BulkProductCreateRequest,
    session: Session,
    current_user,
    row_numbers: list[int] | None = None
):
    created = []
    rejected = []

    try:
        # Step 1: Collect category IDs
        category_ids = {
            item.category_id for item in data.products
        }

        # Step 2: Fetch existing categories
        existing_categories = set(
            session.scalars(
                select(Category.id).where(
                    Category.id.in_(category_ids)
                )
            ).all()
        )

        # Step 3: Fetch existing product names and brands
        # existing_products = session.execute(
        #     select(Product.name, Product.brand)
        # ).all()

        # existing_keys = {
        #     (
        #         normalize_product_value(name),
        #         normalize_product_value(brand),
        #     )
        #     for name, brand in existing_products
        # }

        incoming_keys = {
            (
              normalize_product_value(item.name),
              normalize_product_value(item.brand),
            )
            for item in data.products
        }

        existing_keys = set(
             session.execute(
               select(
                  Product.name_normalized,
                  Product.brand_normalized,
                ).where(
                    tuple_(
                        Product.name_normalized,
                        Product.brand_normalized,
                    ).in_(incoming_keys)
              )
            ).all()
        )

       


        # Track duplicates within the current request
        # seen_keys = set()

        # Step 4: Process each product independently
        for index, item in enumerate(data.products):
            row = row_numbers[index] if row_numbers else index + 1

            product_key = (
                normalize_product_value(item.name),
                normalize_product_value(item.brand),
            )

            # print("Checking product:", item.name, item.brand)
            # print("Normalized key:", product_key)
            # print("Already exists:", product_key in existing_keys)

            # Check duplicate products
            if product_key in existing_keys:
                rejected.append({
                    "row": row,
                    "name": item.name,
                    "reason": "Duplicate product name and brand",
                })
                continue

            # seen_keys.add(product_key)

            # Validate category
            if item.category_id not in existing_categories:
                rejected.append({
                    "row": row,
                    "name": item.name,
                    "reason": f"Category {item.category_id} not found",
                })
                continue

            try:
                # Each product gets its own savepoint
                with session.begin_nested():

                    product = Product(
                        name=item.name,
                        brand=item.brand,
                        name_normalized=normalize_product_value(item.name),
                        brand_normalized=normalize_product_value(item.brand),
                        description=item.description,
                        category_id=item.category_id,
                        created_by_id=current_user.id,
                        updated_by_id=current_user.id,
                            )

                    # Add images
                    for image in item.images:
                        product.images.append(
                            ProductImage(
                                image_url=image.image_url,
                                is_primary=image.is_primary,
                            )
                        )

                    # Add variants
                    for variant in item.variants:
                        product.variants.append(
                            ProductVariant(
                                price=variant.price,
                                color=variant.color,
                                size=variant.size,
                                stock=variant.stock,
                            )
                        )

                    # Add attributes
                    for attribute in item.attributes:
                        product.attributes.append(
                            ProductAttribute(
                                attribute_name=attribute.attribute_name,
                                attribute_value=attribute.attribute_value,
                            )
                        )

                    session.add(product)

                    # Execute INSERT statements
                    session.flush()

                created.append({
                    "row": row,
                    "name": item.name,
                })

                # Prevent duplicates later in this batch : Adds the new product to the duplicate-checking set.Prevents another product later in the same upload from creating the same name-and-brand combination.
                existing_keys.add(product_key)
                # print("Existing product count:", len(existing_keys))
                # print("Incoming products:", len(data.products))
            except IntegrityError as exc:
                constraint_name = getattr(
                     getattr(exc.orig, "diag", None),
                     "constraint_name",
                     None,
                    )

                reason = (
                      f"Constraint violated: {constraint_name}"
                       if constraint_name
                       else "Database integrity error"
                    )

                rejected.append({
                     "row": row,
                     "name": item.name,
                     "reason": reason,
                 })

        # Step 5: Commit all successful products
        session.commit()
               
        return {
            "total": len(data.products),
            "created_count": len(created),
            "rejected_count": len(rejected),
            "created": created,
            "rejected": rejected,
        }

    except Exception:
        session.rollback()
        raise



def bulk_upload_products(
    file: UploadFile,
    session: Session,
    current_user,
):
    workbook = read_excel_file(file)

    try:
        products_data = build_products_data(workbook)

        valid_products, rejected = validate_excel_products(
            products_data
        )

        products = [item["data"] for item in valid_products]
        row_numbers = [item["row"] for item in valid_products]

        if products:
            data = BulkProductCreateRequest(products=products)

            result = bulk_create_products(
                data=data,
                session=session,
                current_user=current_user,
                row_numbers=row_numbers,
            )
        else:
            result = {
                "total": 0,
                "created_count": 0,
                "rejected_count": 0,
                "created": [],
                "rejected": [],
            }

        result["total"] = len(products_data)
        result["rejected"].extend(rejected)
        result["rejected_count"] = len(result["rejected"])

        return result

    finally:
        workbook.close()
        file.file.close()




             
def get_product_by_id(
    product_id: int,
    session: Session,
):
    product = session.scalar(
        select(Product)
        .where(Product.id == product_id,
            Product.is_deleted == False,)
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
        )
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return product
    
def get_soft_deleted_products(
    session: Session,
    request: Request,
    offset: int = 0,
    limit: int = 20,
):
    query = (
        select(Product)
        .where(Product.is_deleted == True)
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
        )
        .order_by(Product.id.desc())
    )

    return offset_pagination(
        session=session,
        query=query,
        request=request,
        offset=offset,
        limit=limit,
    )

def update_product(
    product_id: int,
    data: ProductUpdateRequest,
    session: Session,
    current_user,
):
    product = session.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
        )
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    update_data = data.model_dump(
        exclude_unset=True,
        exclude={"images", "variants", "attributes"},
    )

    try:
        # Update normal product fields
        for key, value in update_data.items():
            setattr(product, key, value)

        product.updated_by_id = current_user.id

        # Replace images when supplied
        if "images" in data.model_fields_set:
            product.images.clear()
            session.flush()

            for image in data.images:
                product.images.append(
                    ProductImage(**image.model_dump())
                )

        # Replace variants when supplied
        if "variants" in data.model_fields_set:
            product.variants.clear()
            session.flush()

            for variant in data.variants:
                product.variants.append(
                    ProductVariant(**variant.model_dump())
                )

        # Replace attributes when supplied
        if "attributes" in data.model_fields_set:
            product.attributes.clear()
            session.flush()

            for attribute in data.attributes:
                product.attributes.append(
                    ProductAttribute(**attribute.model_dump())
                )

        session.commit()
        session.refresh(product)

        return product

    except Exception:
        session.rollback()
        raise


def delete_product(
    product_id: int,
    session: Session,
):
    product = session.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    try:
        # session.delete(product)
        #soft delete instead deleting permanently
        product.is_deleted = True
        session.commit()

        return {
            "message": "Product deleted successfully"
        }

    except Exception:
        session.rollback()
        raise

def restore_soft_deleted_product(product_id: int, session: Session):
    product = session.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.is_deleted.is_(True),
        )
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Deleted product not found",
        )

    product.is_deleted = False

    session.commit()
    session.refresh(product)

    return {
        "message": "Product restored successfully"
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



