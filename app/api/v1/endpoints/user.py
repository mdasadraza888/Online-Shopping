from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session


from app.schemas.user import UserResponse
from app.api.deps import get_current_user
from app.models.user import User
from app.core import encryption


user_route = APIRouter()

@user_route.get("/me")
def get_user_profile(current_user: User = Depends(get_current_user)):
    
    return {"user_id": current_user.user_id,
        "name": encryption.decrypt_data(encrypted_data=current_user.name), 
        "email": encryption.decrypt_data(encrypted_data=current_user.email),
        "Phone": encryption.decrypt_data(encrypted_data=current_user.phone)
    }



