from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.core import exceptions as ex

def create_cart(db: Session, user_id: int):
    try:
        new_cart = Cart(user_id=user_id)
        db.add(new_cart)
        db.commit()
        db.refresh(new_cart)

        return new_cart
    except Exception as e:
        db.rollback()
        raise Exception(f"Error creating cart: {str(e)}")


def delete_cart(db: Session, user_id: int):
    try:
        cart = db.query(Cart).filter(Cart.user_id == user_id).first()

        if not cart:
            raise ex.CartNotFoundException("Cart not found for the user.")

        db.delete(cart)
        db.commit()
    except Exception as e:
        db.rollback()
        raise Exception(f"Error deleting cart: {str(e)}")

def get_cart_by_user_id(db: Session, user_id: int):
    try:
        cart = db.query(Cart).filter(Cart.user_id == user_id).first()

        return cart
    except Exception as e:
        raise Exception(f"Error retrieving cart: {str(e)}")



    