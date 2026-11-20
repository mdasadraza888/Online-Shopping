from fastapi import APIRouter, Depends, HTTPException, Request, status, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session
from app.schemas import user as user_schema
from app.crud import crud_user
from app.schemas import token
from app.core.database import get_db
from app.core import security
from jose import jwt, JWTError
from app.core.config import settings
from app.core import exceptions as ex
from app.api import deps
from app.core import redis
from app.services import email_service
from app.models import user as User
from app.models.reset_password import ResetPassword
import sqlalchemy as sq
from datetime import datetime, timezone, timedelta

router = APIRouter()

@router.post("/api/v1/endpoints/auth/sign-up", response_model=user_schema.UserResponse)
def register(user: user_schema.UserRequest, background_taks: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        db_user = crud_user.get_user(db=db, email=user.email)

        if db_user:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

        new_user = crud_user.create_user(db=db, user=user)

        background_taks.add_task(
            email_service.send_email,
            email=user.email,
            username=user.name,
        )
        
        return new_user
    except:
        db.rollback()
        raise ex.AuthenticationException("Server error.")

@router.post("/api/v1/endpoints/auth/login")
def logs_in(background_taks: BackgroundTasks, credentials: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    try:
        if not credentials.password:
            raise ex.AuthenticationException("password is required.")

        if len(credentials.password) > 128:
            raise ex.AuthenticationException("password is too long.")
        
        db_user = security.authentication_user(
            db=db,
            email=credentials.username,
            password=credentials.password,
        )

        if not db_user:             
            raise ex.AuthenticationException("you did not registered yourself yet.")

        if deps.role_checker(role=db_user.role):
            raise ex.AuthenticationException("Sorry you can't log in.")

        otp = email_service.generate_otp()

        background_taks.add_task(
            email_service.send_otp_email,
            email=db_user.email,
            username=db_user.name,
            otp=otp,
        )
        
        
        if not otp:
            raise ex.AuthenticationException("Invalid otp.")

        otp_token = security.create_otp_token(data={'sub': db_user.email, 'otp': otp, "role": db_user.role})

        return {"status": "success", "otp_token": otp_token}
    except:
        db.rollback()
        raise 

@router.post("/api/v1/endpoints/auth/refresh_token", response_model=token.RefreshTokenResponse)
def new_access_token(refresh_token: str):
    try:
        payload = deps.decode_token(token=refresh_token)

        if payload.get('type') != 'refresh':
            raise ex.AuthenticationException("Invalid token type. Expected a refresh token.") 

        if not payload.get("sub"):
            raise ex.AuthenticationException("Invalid token payload. Missing 'email' claim.")

        new_access_token = security.create_access_token(data={'sub': payload.get("sub"), "role": payload.get("role")})
        return {"access_token": new_access_token, "token_type": "Bearer"}
    except JWTError:
        raise ex.AuthenticationException("Invalid refresh token.")

@router.post("/api/v1/endpoints/auth/logout")
def logout(refresh_token: str):
    payload = deps.decode_token(token=refresh_token)

    if not payload.get("jti"):
        raise ex.AuthenticationException("Invalid request for logout")

    redis.revoke_token(jti=payload.get("jti"), expires_in=settings.EXPIRY_TIME)

    return {'status': "success", "message": "Logout Successfully."}

@router.post("/api/v1/endpoints/auth/forgot-password")
def forgot_password(email: str, background_task: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        db_user = crud_user.get_user(db=db, email=email)

        if not db_user:
            raise ex.AuthenticationException("You did not registered yet.")

        reset_token = security.create_reset_token(data={'sub': db_user.email, "role": db_user.role})

        if not reset_token:
            raise ex.AuthenticationException("something went wrong with the reset token.")

        background_task.add_task(
            email_service.send_email_reset_password,
            email=db_user.email,
            username=db_user.name,
            reset_token=reset_token
        )

        hashed_reset_token = security.hash_reset_token(reset_token=reset_token)
        new_reset_password = ResetPassword(
            user_id=db_user.id,
            token_hash=hashed_reset_token,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.RESET_PASSWORD_EXPIRATION_TIME),
            created_at=datetime.now(timezone.utc)
        )

        db.add(new_reset_password)
        db.commit()
        db.refresh(new_reset_password)

        return reset_token
    except:
        db.rollback()
        raise 

@router.post("/api/v1/endpoints/auth/reset-password")
async def reset_password(payload_reset: user_schema.UserResetPassword, db: Session = Depends(get_db)):
    try:
        payload = deps.decode_token(token=payload_reset.reset_token)

        if payload.get('type') != 'reset_password':
            raise ex.AuthenticationException("Invalid token type. Expected a reset password token.")

        if not payload.get("sub"):
            raise ex.AuthenticationException("Invalid token payload Missing 'email' claim.")

        db_user = crud_user.get_user(db=db, email=payload.get("sub"))

        if not db_user:
            raise ex.AuthenticationException("You did not registered yet.")

        hashed_password = security.get_hash_password(payload_reset.password)

        stmt = sq.update(User.User).where(User.User.email == payload.get("sub")).values(password_hash=hashed_password)
        used_at = datetime.now(timezone.utc)
        stmt1 = sq.update(ResetPassword).where(ResetPassword.user_id == db_user.id).values(used_at=used_at)

        db.execute(stmt)
        db.commit()
        db.execute(stmt1)
        db.commit()

        return {"status": "success", "message": "password has been reset successfully."}
    except:
        db.rollback()
        raise
        

@router.post("/api/v1/endpoints/auth/verify-account")
def account_verification(otp_payload: token.OtpVerification, db: Session = Depends(get_db)):
    try:
        payload = deps.decode_token(token=otp_payload.otp_token)

        db_user = crud_user.get_user(db=db, email=payload.get("sub"))

        if not db_user:
            raise ex.AuthenticationException("You did not registered yet.")

        if payload.get('otp') != otp_payload.otp:
            raise ex.AuthorizationException("Otp is invalid.")
        else:
            access_token = security.create_access_token(data={'sub': payload.get("sub"), 'role': payload.get("role")})
            refresh_token = security.create_refresh_token(data={'sub': payload.get("sub"), 'role': payload.get("role")})
            
        if not db_user.is_verified:
            stmt = sq.update(User.User).where(User.User.email == payload.get("sub")).values(is_verified=True)
            db.execute(stmt)
            db.commit()
        
        return access_token
    except:
        raise