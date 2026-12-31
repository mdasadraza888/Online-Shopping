from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta


from app.schemas.user import UserResponse, UserUpdate
from app.api.deps import get_current_user, decode_token
from app.models.user import User
from app.core import encryption
from app.core.config import settings
from app.crud import crud_user
from app.core.database import get_db
from app.core import exceptions as ex


user_route = APIRouter()

@user_route.get("/me")
def get_user_profile(current_user: User = Depends(get_current_user)):
    
    return {"user_id": current_user.user_id,
        "name": encryption.decrypt_data(encrypted_data=current_user.name), 
        "email": encryption.decrypt_data(encrypted_data=current_user.email),
        "Phone": encryption.decrypt_data(encrypted_data=current_user.phone)
    }

@user_route.patch("/api/v1/endpoints/user/update-informaiton")
def update_user_info(request: Request, user_info: UserUpdate, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        raise ex.AuthenticationException("Access token not founded.")

    payload = decode_token(token=access_token)
    if payload.get("type") != "access_token":
        raise ex.AuthenticationException("Invalid type of access token")
    if datetime.fromtimestamp(payload.get("exp"), tz = timezone.utc) > datetime.now(timezone.utc) + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_TIME):
        raise ex.AuthenticationException("Times out")

    db_user = crud_user.update_user(db=db, email=payload.get("sub"), payload=user_info)

    return {"status": "success", "msg": "Your information has been updated."}