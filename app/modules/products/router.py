from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.core.schemas import OffsetPaginationResponse
from app.modules.auth.dependencies import get_current_user
from app.modules.products.schemas import (
    BulkProductCreateRequest,
    BulkProductResponse,
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
)
from app.modules.products.service import bulk_create_products, bulk_upload_products, create_category, create_product, delete_category, delete_product, get_categories, get_category_by_id, get_soft_deleted_products, get_product_by_id, get_products, restore_soft_deleted_product, update_category, update_product
from app.modules.roles.dependencies import require_permission
from fastapi import UploadFile, File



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


@products_router.post("/bulk",
    response_model=BulkProductResponse,)
def bulk_create_products_endpoint(
    data: BulkProductCreateRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.create")),
):
    return bulk_create_products(
        data=data,
        session=session,
        current_user=current_user,
    )


@products_router.get("/all-products", response_model=OffsetPaginationResponse[ProductResponse],)
def get_products_endpoint(
    request: Request,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = None,
    category_id: int | None = None,
    product_status: str | None = None,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return get_products(
        session=session,
        request=request,
        offset=offset,
        limit=limit,
        search=search,
        category_id=category_id,
        product_status=product_status,
    )


@products_router.post("/bulk-excel-file-upload",
    response_model=BulkProductResponse,)
def bulk_excel_file_upload_products_endpoint(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.create")),
):
    return bulk_upload_products(
        file=file,
        session=session,
        current_user=current_user,
    )

@products_router.get(
    "/deleted",
    response_model=OffsetPaginationResponse[ProductResponse], 
)
def get_soft_deleted_products_endpoint(
    request: Request,
    offset: int = 0,
    limit: int = 20,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return get_soft_deleted_products(
        session=session,
        request=request,
        offset=offset,
        limit=limit,
    )



@products_router.put(
    "/{product_id}/restore-product",
)
def restore_soft_deleted_products_endpoint(
    product_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return restore_soft_deleted_product(
        product_id=product_id,
        session=session,
    )

@products_router.get(
    "/{product_id}",
    response_model=ProductResponse,
)
def get_product_by_id_endpoint(
    product_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.read")),
):
    return get_product_by_id(
        product_id=product_id,
        session=session,
    )



@products_router.put("/{product_id}", response_model=ProductResponse)
def update_product_endpoint(
    product_id: int,
    data: ProductUpdateRequest,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.update")),
):
    return update_product(
        product_id=product_id,
        data=data,
        session=session,
        current_user=current_user,
    )

@products_router.delete("/{product_id}")
def delete_product_as_soft_endpoint(
    product_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("products.delete")),
):
    return delete_product(
        product_id=product_id,
        session=session,
    )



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