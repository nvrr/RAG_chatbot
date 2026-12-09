from fastapi import HTTPException, UploadFile
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from collections import defaultdict
from pydantic import ValidationError
from app.modules.products.schemas import ProductCreateRequest

def read_excel_file(file: UploadFile):
    # Check file extension
    if not file.filename or not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Only .xlsx files are supported",
        )

    try:
        file.file.seek(0)

        workbook = load_workbook(
            file.file,
            read_only=True,
            data_only=True,
        )

        # Check required sheets
        required_sheets = {
            "Products",
            "Variants",
            "Images",
            "Attributes",
        }

        if not required_sheets.issubset(workbook.sheetnames):
            workbook.close()
            raise HTTPException(
                status_code=400,
                detail="Excel file is missing required sheets",
            )

        return workbook

    except InvalidFileException:
        raise HTTPException(
            status_code=400,
            detail="Invalid Excel file",
        )



def read_sheet(workbook, sheet_name: str):
    sheet = workbook[sheet_name]

    rows = sheet.iter_rows(values_only=True)

    headers = next(rows, None)

    if not headers:
        return []

    return [
        dict(zip(headers, row))
        for row in rows
        if any(value is not None for value in row)
    ]



def build_products_data(workbook):
    products = read_sheet(workbook, "Products")
    variants = read_sheet(workbook, "Variants")
    images = read_sheet(workbook, "Images")
    attributes = read_sheet(workbook, "Attributes")

    # Group related data by product_ref
    variants_map = defaultdict(list)
    images_map = defaultdict(list)
    attributes_map = defaultdict(list)

    for row in variants:
        variants_map[row["product_ref"]].append({
            "price": row["price"],
            "color": row.get("color"),
            "size": row.get("size"),
            "stock": row.get("stock") or 0,
        })

    for row in images:
        images_map[row["product_ref"]].append({
            "image_url": row["image_url"],
            "is_primary": row.get("is_primary") or False,
        })

    for row in attributes:
        attributes_map[row["product_ref"]].append({
            "attribute_name": row["attribute_name"],
            "attribute_value": row["attribute_value"],
        })

    # Attach related data to each product
    result = []

    for product in products:
        ref = product["product_ref"]

        result.append({
            "name": product["name"],
            "description": product.get("description"),
            "brand": product.get("brand"),
            "category_id": product["category_id"],
            "variants": variants_map[ref],
            "images": images_map[ref],
            "attributes": attributes_map[ref],
        })

    return result



def validate_excel_products(products_data):
    valid_products = []
    rejected = []

    for row_number, product in enumerate(products_data, start=2):
        try:
            validated_product = ProductCreateRequest.model_validate(product)

            valid_products.append({
                "row": row_number,
                "data": validated_product,
            })

        except ValidationError as exc:
            rejected.append({
                "row": row_number,
                "name": product.get("name"),
                "reason": str(exc),
            })

    return valid_products, rejected







