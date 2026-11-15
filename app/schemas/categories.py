from pydantic import BaseModel, ConfigDict

class CategoryRequest(BaseModel):
    name: str | None = None
    slug: str 
    parent_id: int | None = None

    model_config = ConfigDict(from_attributes=True)

class CategoryResponse(BaseModel):
    id: int
    name: str
    parent_id: int | None 

class CategoryUpdate(BaseModel):
    name: str | None = None
    parent_id: int | None = None

    model_config = ConfigDict(from_attributes=True)