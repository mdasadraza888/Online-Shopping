from fastapi import APIRouter, UploadFile, File, Depends, Form, HTTPException, status
from typing import List, Annotated
from uuid import uuid4
from pathlib import Path
from sqlalchemy.orm import Session


from app.api import deps
from app.core.database import get_db
from app.core import exceptions as ex
from app.crud import crud_product_images
from app.models.product import Product
from app.schemas.product_image import ProductImageResponse
from app.services.image_processing import create_thumbnail



image_router = APIRouter()

@image_router.post("/app/api/v1/endpoints/product/{product_id}/images/uploading-single",
    response_model=ProductImageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(deps.require_permissions("product_images", "create"))]
)
async def uploading_one_product_image(
    product_id: int,
    file: UploadFile = File(...),
    alt_text: str | None = Form(default=None),
    is_primary: bool = Form(default=False),
    sort_order: int = Form(default=0, ge=0),
    db: Session = Depends(get_db),
):
    if db.get(Product, product_id) is None:
        raise ex.ProductNotFoundException("Product not found.")

    extension = Path(file.filename or "").suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPG, PNG, and WebP images are supported.",
        )

    image_bytes = await file.read()
    file_name = f"{uuid4().hex}{extension}"

    image_dir = Path("media/product_images")
    thumbnail_dir = Path("media/thumbnails")
    image_dir.mkdir(parents=True, exist_ok=True)
    thumbnail_dir.mkdir(parents=True, exist_ok=True)

    image_path = image_dir / file_name
    thumbnail_path = thumbnail_dir / f"{Path(file_name).stem}.jpg"

    try:
        image_path.write_bytes(image_bytes)
        create_thumbnail(image_bytes=image_bytes, thumbnail_path=thumbnail_path)
        return crud_product_images.create_product_image(
            db=db,
            product_id=product_id,
            image_url=str(image_path).replace("\\", "/"),
            thumbnail_url=str(thumbnail_path).replace("\\", "/"),
            alt_text=alt_text,
            is_primary=is_primary,
            sort_order=sort_order,
        )
    except Exception:
        image_path.unlink(missing_ok=True)
        thumbnail_path.unlink(missing_ok=True)
        raise

@image_router.post("/app/api/v1/endpoints/product/{product_id}/images/uploading-multi")
def uploading_multi_product_images(files: Annotated[List[UploadFile], File(description="Uploading multiple files")]):
    pass

@image_router.get("/app/api/v1/endpoints/product/{product_id}/all-images")
def all_images_of_one_product():
    pass

@image_router.get("/app/api/v1/endpoints/product/{product_id}/images/{id}")
def one_image_of_one_product():
    pass

@image_router.patch("/app/api/v1/endpoints/product/{product_id}/images/{id}")
def updating_alttext_and_sort_order():
    pass

@image_router.patch("/app/api/v1/endpoints/product/{product_id}/images/{id}/primary-images")
def seting_a_primary_image():
    pass

@image_router.delete("/app/api/v1/endpoints/product/{product_id}/images/{id}/delete-images")
def deleting_an_image():
    pass