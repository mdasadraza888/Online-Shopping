from sqlalchemy.orm import Session
from app.models.category import Category
from app.schemas import categories as category_schema
from app.core import exceptions as ex

def create_category(db: Session, category: category_schema.CategoryRequest):
    try:
        new_category = Category(
            name=category.name,
            slug=category.slug,
            parent_id=category.parent_id
        )

        db.add(new_category)
        db.commit()
        db.refresh(new_category)

        return new_category
    except Exception as e:
        db.rollback()
        raise Exception(f"Error creating category: {str(e)}")

def get_category(db: Session, slug: str):
    return db.query(Category).filter(Category.slug == slug).first()

def update_category(db: Session, slug: str, payload: category_schema.CategoryUpdate):
    try:
        db_category = get_category(db=db, slug=slug)

        if not db_category:
            ex.AuthenticationException("The category does not exist in the database.")

        data = payload.model_dump(exclude_unset=True)

        for field, value in data.items():
            setattr(db_category, field, value)

        db.commit()
        db.refresh(db_category)

        return db_category
    except Exception as e:
        db.rollback()
        raise Exception(f"Error at updating category: {str(e)}")

def delete_category(db: Session, slug: str):
    try:
        db_category = get_category(db=db, slug=slug)

        if not db_category:
            raise ex.AuthenticationException("Sorry!, the category does not exist in the database.")

        db.delete(db_category)
        db.commit()

        return db_category
    except Exception as e:
        db.rollback()
        raise Exception(f"Error at deleting category: {str(e)}")
