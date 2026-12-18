from fastapi import APIRouter, Depends, Cookie, HTTPException, status, Request, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.crud import crud_cart
from app.core import exceptions as ex
from app.api import deps


cart_router = APIRouter()


# Create a cart endpoint before signup
@cart_router.post("/api/v1/endpoints/create-cart/after-signup")
def create_cart(db: Session = Depends(get_db), request: Request = None):
    try:

        access_token = request.cookies.get("access_token") if request else None
        if not access_token:
            raise ex.AuthenticationException("Access token is missing.")

        payload = deps.decode_token(access_token)

        user_cart = crud_cart.get_cart_by_user_id(db=db, user_id=payload.get("id"))

        if user_cart:
            return {"status": "Already Exists", "message": "cart already exists for the user."}
    
        new_cart = crud_cart.create_cart(db=db, user_id=payload.get('id') if payload.get('id') else payload.get("id"))

        if not new_cart:
            raise ex.CartNotFoundException("Failed to create cart.")

        return new_cart
    # except Exception as e:
    #     raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    except:
        raise

