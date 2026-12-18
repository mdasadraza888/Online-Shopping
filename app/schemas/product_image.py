from pydantic import BaseModel, Field, ConfigDict

class ProductImageUpdate(BaseModel):
    alt_text: str | None = None
    sort_order: int | None = Field(default=None, ge=0)


class ProductImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    product_id: int
    image_url: str
    thumbnail_url: str
    alt_text: str | None
    is_primary: bool
    sort_order: int

