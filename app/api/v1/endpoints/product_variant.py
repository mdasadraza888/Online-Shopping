from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session


from app.schemas import product
from app.crud import crud_product_variant
from app.core.database import get_db
from app.api import deps
from app.core import exceptions as ex

product_variant_router = APIRouter()

@product_variant_router.post("/app/api/v1/endpoints/create/product-varinat",
    response_model=product.ProductVariantResponse,
    dependencies=[Depends(deps.require_permissions("product_variants", "'create"))]
)
def create_product_variant_api(product_var_payload: product.ProductVariantRequest, db: Session = Depends(get_db)):
    try:
        new_product_variant = crud_product_variant.create_product_variant(db=db, product_variant=product_var_payload)

        if not new_product_variant:
            raise ex.ProductNotFoundException("something went wrong.")

        return new_product_variant
    except:
        db.rollback()
        raise

@product_variant_router.get("/app/api/v1/endpoints/get/product-variant/{sku}",
    response_model=product.ProductVariantResponse,
    dependencies=[Depends(deps.require_permissions("product_variants", "read"))]
)
def grabbing_product_variant_api(sku: str, db: Session = Depends(get_db)):
    try:
        db_product_variant = crud_product_variant.get_product_variant(db=db, sku=sku)

        if not db_product_variant:
            raise ex.ProductNotFoundException("The product variant for this product does not exist.")

        return db_product_variant
    except:
        db.rollback()
        raise

@product_variant_router.patch("/app/api/v1/endpoints/update/product-variant/{sku}",
    response_model=product.ProductVariantResponse,
    dependencies=[Depends(deps.require_permissions("product_varinats", "update"))]
)
def updaing_product_variant_api(sku: str, updated_product_varinat, db: Session = Depends(get_db)):
    try:

        new_updated_product_var = crud_product_variant.updating_product_variant(db=db, sku=sku, updated_product_variant=updated_product_varinat)

        if not new_updated_product_var:
            raise ex.ProductNotFoundException("The product variant updating went wrong.")

        return new_updated_product_var
    except:
        db.rollback()
        raise

@product_variant_router.delete("/app/api/v1/endpoints/delete/product-varinat/{sku}",
    response_model=product.ProductVariantResponse,
    dependencies=[Depends(deps.require_permissions("product_variants", "delete"))]
)
def deleting_product_variant_api(sku: str, db: Session = Depends(get_db)):
    try:
        deleted_product_variant = crud_product_variant.delete_product_variant(db=db, sku=sku)

        if not deleted_product_variant:
            raise ex.ProductNotFoundException("The deleting product variant, something went wrong")

        return deleted_product_variant
    except:
        db.rollback()
        raise