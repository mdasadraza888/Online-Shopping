from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone


from app.core.config import settings
from app.models.user import RoleType, User
from app.core.database import get_db
from app.crud import crud_user
from app.core import exceptions
from app.core import encryption
from app.services import session_management

ALGORITHM = settings.ALGORITHM

my_token = OAuth2PasswordBearer(tokenUrl="/Auth/api/v1/endpoints/auth/login")

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise exceptions.AuthenticationException("Invalid authentication credentials")

def get_current_user(request: Request, db: Session = Depends(get_db)): # , token = Depends(my_token) i can use it when you will want to use Oauth2passwordBearer
    try:
        access_token = request.cookies.get("access_token")
        if not access_token:
            raise exceptions.AuthenticationException("Sorry first log in.")
        payload = decode_token(token=access_token)

        if payload.get("type") != "access_token":
            raise exceptions.AuthenticationException("sorry, the token type is not matched.")

        if not payload.get('jti'):
            raise exceptions.AuthenticationException("Invalid jwt id")
        if datetime.fromtimestamp(payload.get("exp"), tz=timezone.utc) > datetime.now(timezone.utc) + timedelta(seconds=604800): 
            raise exceptions.AuthenticationException("times out for new access token again login.")

        if not session_management.get_session_mapped_data(user_id=payload.get("user_id")):
            raise exceptions.AuthenticationException("Invalid token")

        # if is_token_revoked(jti=payload.get('jti')):
        #     raise exceptions.AuthenticationException("Invalid session")
        
        if not payload.get('sub'):
            raise exceptions.AuthenticationException("Invalid email credentials")

        # if payload.get('role') not in allowed_roles:
        #     raise exceptions.AuthenticationException("You are not valid at here.")
        
    except JWTError as exc:
        raise exceptions.AuthenticationException("Invalid jwt error credentials")

    user = crud_user.get_user(db, email=payload.get('sub'))
    if not user:
        raise exceptions.AuthenticationException("Invalid authentication credentials")
        
    return user


allowed_roles = ["SUPER_ADMIN", 
    "MANAGER",
    "CATALOG_MANAGER",
    "SUPPORT",
    "WAREHOUSE",
    "CUSTOMER",
    "VENDOR"
]

def role_checker():
    def is_valid_user(current_user: User = Depends(get_current_user)) -> bool:
        if _role_key(current_user.role) in allowed_roles:
            return True

        return False

    return is_valid_user


def _role_key(role: RoleType | str) -> str:
    return role.name if isinstance(role, RoleType) else role.upper()


ROLE_PERMISSIONS = {
    "SUPER_ADMIN": {
        "users": ["create", "read", "update", "delete"],
        "products": ["create", "read", "update", "delete"],
        "categories": ["create", "read", "update", "delete"],
        "product_variants": ["create", "read", "update", "delete"],
        "orders": ["create", "read", "update", "delete"],
        "payments": ["create", "read", "update", "delete"],
        "inventory": ["create", "read", "update", "delete"],
        "coupons": ["create", "read", "update", "delete"],
        "reviews": ["create", "read", "update", "delete"],
        "wishlists": ["create", "read", "update", "delete"],
        "addresses": ["create", "read", "update", "delete"],
        "cart": ["create", "read", "update", "delete"],
        "product_images": ["create", "read", "update", "delete"]
    },

    "MANAGER": {
        "users": ["read", "update"],
        "products": ["create", "read", "update", "delete"],
        "categories": ["create", "read", "update", "delete"],
        "product_variants": ["create", "read", "update", "delete"],
        "orders": ["read", "update"],
        "payments": ["read"],
        "inventory": ["read", "update"],
        "coupons": ["create", "read", "update"],
        "reviews": ["read", "update"],
        "wishlists": ["read"],
        "addresses": ["read"],
        "cart": ["read"],
        "product_images": ["create", "read", "update", "delete"]
    },

    "CATALOG_MANAGER": {
        "products": ["create", "read", "update", "delete"],
        "categories": ["create", "read", "update", "delete"],
        "product_variants": ["create", "read", "update", "delete"],
        "reviews": ["read", "update"],
        "inventory": ["read"],
        "product_images": ["create", "read", "update", "delete"]
    },

    "SUPPORT": {
        "users": ["read"],
        "products": ["read"],
        "categories": ["read"],
        "orders": ["read", "update"],
        "payments": ["read"],
        "reviews": ["read"],
        "addresses": ["read"],
    },

    "WAREHOUSE": {
        "products": ["read"],
        "product_variants": ["read"],
        "inventory": ["read", "update"],
        "orders": ["read", "update"],
    },

    "CUSTOMER": {
        "products": ["read"],
        "categories": ["read"],
        "product_variants": ["read"],
        "cart": ["create", "read", "update", "delete"],
        "orders": ["create", "read"],
        "payments": ["create", "read"],
        "reviews": ["create", "read", "update", "delete"],
        "wishlists": ["create", "read", "update", "delete"],
        "addresses": ["create", "read", "update", "delete"],
        "product_images": ["read"]
    },

    "VENDOR": {
        "products": ["create", "read", "update"],
        "product_variants": ["create", "read", "update"],
        "inventory": ["read", "update"],
        "orders": ["read"],
    },
}

def require_permissions(resource: str, action: str):

    def has_permission(
        current_user: User = Depends(get_current_user)
    ) -> None:

        role = _role_key(current_user.role)

        allowed_actions = ROLE_PERMISSIONS.get(role, {}).get(resource, [])

        if action not in allowed_actions:
            raise exceptions.AuthorizationException("You can't perform this action.")

    return has_permission
