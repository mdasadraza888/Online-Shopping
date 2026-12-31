from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import timedelta, datetime, timezone
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import uuid4
import hashlib
# from google.auth.transport import requests as google_requests
# from google.oauth2 import id_token # Openid




from app.schemas.token import TokenData
from .config import settings
from app.crud import crud_user
from app.core import exceptions
from app.core import encryption

pwd_context = CryptContext(
    schemes=["pbkdf2_sha256", "bcrypt"],
    deprecated="auto"
)

def hash_reset_token(reset_token: str):
    return hashlib.sha256(reset_token.encode("utf-8")).hexdigest()

def get_hash_password(password: str):
    return pwd_context.hash(password)

def verify_hashed_password(normal_password, hashed_password):
    return pwd_context.verify(normal_password, hashed_password)

def authentication_user(db: Session, email: str, password: str): # Implement Hmac before using it.
    db_user = crud_user.get_user(db=db, email=email)
    if not db_user:
        # raise exceptions.AuthenticationException("Invalid user credentials")
        return None
    if not verify_hashed_password(password, db_user.password_hash):
        # raise exceptions.AuthenticationException("Invalid user password!")
        return None

    return db_user

def create_access_token(data: dict, expiry: int | None = None):
    to_encode = data.copy()
    if expiry is not None:
        expiry = datetime.now(timezone.utc) + timedelta(seconds=expiry)
    else:
        expiry = datetime.now(timezone.utc) + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_TIME)

    to_encode.update({'jti': str(uuid4()), 'exp': expiry, 'type': 'access_token'})

    my_token = jwt.encode(to_encode, settings.SECRET_KEY, settings.ALGORITHM)
    
    return my_token

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(seconds=settings.REFRESH_TOKEN_EXPIRE_TIME)

    to_encode.update({'jti': str(uuid4()), 'exp': expire, 'type': 'refresh_token'})

    refresh_token = jwt.encode(to_encode, settings.SECRET_KEY, settings.ALGORITHM)

    return refresh_token

# def verify_google_token(token: str) -> dict:

#     try:

#         google_data = id_token.verify_oauth2_token(
#             token,
#             google_requests.Request(),
#             settings.GOOGLE_CLIENT_ID
#         )

#         if google_data.get("iss") not in [
#             "accounts.google.com",
#             "https://accounts.google.com"
#         ]:
#             raise ValueError("Invalid Google issuer")

#         if not google_data.get("email_verified"):
#             raise ValueError("Google email is not verified")

#         if not google_data.get("sub"):
#             raise ValueError("Google account ID is missing")

#         if not google_data.get("email"):
#             raise ValueError("Google email is missing")

#         return {
#             "google_id": google_data["sub"],
#             "email": google_data["email"].strip().lower(),
#             "name": google_data.get("name") or "Customer"
#         }

#     except ValueError:
#         raise exceptions.AuthenticationException(
        #     "Invalid or expired Google ID token."
        # )