from sqlalchemy.orm import Session
from app.core import exceptions as ex
from app.models.productvariant import ProductVariant
from app.schemas import product as product_schema


def create_product_variant(db: Session, product_variant: product_schema.ProductVariantRequest):
    try:
        new_product_variant = ProductVariant(
            product_id=product_variant.product_id,
            size=product_variant.size,
            color=product_variant.color,
            sku=product_variant.sku,
            price_override=product_variant.price_override,
            stock=product_variant.stock
        )

        db.add(new_product_variant)
        db.commit()
        db.refresh(new_product_variant)

        return new_product_variant
    except Exception as e:
        db.rollback()
        raise Exception(f"Error creating product variant: {str(e)}")

def get_product_variant(db: Session, sku: str):
    return db.query(ProductVariant).filter(ProductVariant.sku == sku).first()

def delete_product_variant(db: Session, sku: str):
    try:
        db_product_variant = get_product_variant(db=db, sku=sku)

        if not db_product_variant:
            raise ex.ProductNotFoundException("This product variant does not exist in the database.")

        db.delete(db_product_variant)
        db.commit()
        db.refresh(db_product_variant)

        return db_product_variant
    except Exception as e:
        db.rollback()
        raise Exception(f"Something went wrong: {str(e)}")

def updating_product_variant(db: Session, sku: str, updated_product_variant: product_schema.ProductVariantUpdate):
    try:
        db_product_variant = get_product_variant(db=db, sku=sku)

        if not db_product_variant:
            raise ex.ProductNotFoundException("This product variant does not exist in the database.")

        data = updated_product_variant.model_dump(exclude_unset=True)

        for field, value in data.items():
            setattr(db_product_variant, field, value)

        db.commit()
        db.refresh(db_product_variant)
        return db_product_variant
    except Exception as e:
        db.rollback()
        raise Exception(f"Error updating product variant: {str(e)}")

    