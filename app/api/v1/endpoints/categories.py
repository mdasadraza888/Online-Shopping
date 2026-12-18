from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session


from app.schemas import categories as category
from app.crud import crud_categories
from app.core.database import get_db
from app.core import exceptions as ex
from app.api import deps

category_router = APIRouter()

@category_router.post("/api/v1/endpoints/categories/create",
    response_model=category.CategoryResponse,
    dependencies=[Depends(deps.require_permissions("categories", "create"))]
)
def create_category_api(category_payload: category.CategoryRequest, db: Session = Depends(get_db)):
    try:
        
        new_category = crud_categories.create_category(db=db, category=category_payload)

        if not new_category:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to create category")

        return new_category
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@category_router.get("/api/v1/endpoints/categories/get/{slug}", 
    response_model=category.CategoryResponse,
    dependencies=[Depends(deps.require_permissions("categories", "read"))]
)
def get_category_api(slug: str, db: Session = Depends(get_db)):
    try:
        category_data = crud_categories.get_category(db=db, slug=slug)

        if not category_data:
            raise ex.AuthenticationException("category not found in the data")

        return category_data
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@category_router.patch("/api/v1/endpoints/categories/update/{slug}", 
    response_model=category.CategoryResponse,
    dependencies=[Depends(deps.require_permissions("categories", "update"))]
)
def update_category_api(slug: str, category_payload: category.CategoryUpdate, db: Session = Depends(get_db)):
    try:

        updated_data = crud_categories.update_category(db=db, slug=slug, payload=category_payload)

        if not updated_data:
            raise ex.CategoryNotFoundException("The category does not exist.")

        return updated_data
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@category_router.delete("/api/v1/endpoints/categories/delete/{slug}",
    response_model=category.CategoryResponse,
    dependencies=[Depends(deps.require_permissions("categories", "delete"))]
)
def delete_category_api(slug: str, db: Session = Depends(get_db)):
    try:
    
        deleted_category = crud_categories.delete_category(db=db, slug=slug)

        if not deleted_category:
            raise ex.CategoryNotFoundException("Something went wrong.")

        return deleted_category
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

