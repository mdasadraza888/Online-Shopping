import re
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional

class UserRequest(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator('password')
    @classmethod
    def validate_password(cls, value):
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password must have at least one uppercase letter")

        if not re.search(r"[a-z]", value):
            raise ValueError("Password must have at least one lowercase letter")
    
        if not re.search(r"\d", value):
            raise ValueError("Password must have at least one digit")

        if not re.search(r"[^a-zA-Z0-9]", value):
            raise ValueError("Password must have at least one special character")

        return value
        
    phone: str | None = None

   
class UserResponse(BaseModel):
    id: int
    user_id: str
    name: str
    email: str
    phone: str | None
    hmac_email: str

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)

class OtpVerificationRequest(BaseModel):
    otp: str = Field(pattern=r"^\d{6}$")
    pre_session_auth_key: str

class UserResetPassword(BaseModel):
    reset_token: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator('password')
    @classmethod
    def validate_password(cls, value):
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password must have at least one uppercase letter")

        if not re.search(r"[a-z]", value):
            raise ValueError("Password must have at least one lowercase letter")
    
        if not re.search(r"\d", value):
            raise ValueError("Password must have at least one digit")

        if not re.search(r"[^a-zA-Z0-9]", value):
            raise ValueError("Password must have at least one special character")

        return value


