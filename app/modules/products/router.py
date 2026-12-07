from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.products.models import Category
from app.modules.products.schemas import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
    ProductCreateRequest,
    ProductResponse,
)
from app.modules.products.service import create_category, create_product, delete_category, get_categories, get_category_by_id, update_category
from app.modules.roles.dependencies import require_permission


products_router = APIRouter(
    prefix="/admin/products",
    tags=["Admin Products"],
)


@products_router.post(
    "/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_endpoint(
    data: ProductCreateRequest,
    session: Session = Depends(get_session),
    current_user = Depends(require_permission("products.create"))
):
    return create_product(data, session, current_user)







#===========================Categories====
@products_router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category_endpoint(
    data: CategoryCreateRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.create")),
):
    return create_category(data, session, current_user)


@products_router.get(
    "/categories",
    response_model=list[CategoryResponse],
)
def get_categories_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return get_categories(session)


@products_router.get(
    "/categories/{category_id}",
    response_model=CategoryResponse,
)
def get_category_by_id_endpoint(
    category_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return get_category_by_id(category_id, session)


@products_router.patch(
    "/categories/{category_id}",
    response_model=CategoryResponse,
)
def update_category_endpoint(
    category_id: int,
    data: CategoryUpdateRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.update")),
):
    return update_category(
        category_id,
        data,
        session,
        current_user,
    )


@products_router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_200_OK,
)
def remove_category(
    category_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.delete")),
):
    return delete_category(category_id, session)

# =============================Categories---END----