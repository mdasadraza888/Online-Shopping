from sqlalchemy.orm import Session
from app.models.product_image import ProductImage


def create_product_image(
    db: Session,
    product_id: int,
    image_url: str,
    thumbnail_url: str,
    alt_text: str | None = None,
    is_primary: bool = False,
    sort_order: int = 0,
) -> ProductImage:
    image = ProductImage(
        product_id=product_id,
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        alt_text=alt_text,
        is_primary=is_primary,
        sort_order=sort_order,
    )

    try:
        db.add(image)
        db.commit()
        db.refresh(image)
        return image
    except Exception:
        db.rollback()
        raise