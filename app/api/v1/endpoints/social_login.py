from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    status,
)

from sqlalchemy.orm import Session


from app.core.database import get_db
from app.core.config import settings
from app.core import security, encryption, exceptions as ex

from app.services import session_management as redis

from app.models import user as User
from app.models.social_indentity import SocialIdentity

from app.models.user import RoleType

from app.core.encryption import hmac_hashed_data, encrypt_data

router = APIRouter(
    prefix="/api/v1/endpoints/auth/social",
    tags=["Social Authentication"]
)


