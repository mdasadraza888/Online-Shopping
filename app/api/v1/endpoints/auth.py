from fastapi import APIRouter, Depends, HTTPException, Request, status, BackgroundTasks, Response
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session
from jose import jwt, JWTError
import sqlalchemy as sq
from datetime import datetime, timezone, timedelta


from app.schemas import user as user_schema
from app.crud import crud_user
from app.schemas import token
from app.core.database import get_db
from app.core import security
from app.core.config import settings
from app.core import exceptions as ex
from app.core.redis import redis_client
from app.core import rate_limit
from app.api import deps
from app.services import session_management as redis
from app.services import email_service
from app.models import user as User
from app.models.reset_password import ResetPassword
from app.core import encryption

router = APIRouter()


@router.post("/api/v1/endpoints/auth/sign-up")
def register(user: user_schema.UserRequest, 
    background_taks: BackgroundTasks, 
    response: Response,
    request: Request,
    db: Session = Depends(get_db),
):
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

        session_id = redis.generate_session_id()
        session_ttl = settings.REFRESH_TOKEN_EXPIRE_TIME # * 24 * 60 * 60 # Convert days to seconds for Redis TTL

        redis.store_session(session_id=session_id, session_ttl=session_ttl, user=new_user)

        access_token = security.create_access_token(data={'user_id': new_user.user_id, 'session_id': session_id, 'sub': user.email, 'role': new_user.role})
        refresh_token = security.create_refresh_token(data={'user_id': new_user.user_id, 'session_id': session_id, 'sub': user.email, 'role': new_user.role})

        response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="lax", expires=settings.ACCESS_TOKEN_EXPIRE_TIME)
        response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="lax", max_age=settings.REFRESH_TOKEN_EXPIRE_TIME)

        ip = request.client.host

        return {"status": "success", "msg": "You registered yourself successfully.", "Ip Address": ip}
    except:
        db.rollback()
        raise 

@router.post("/api/v1/endpoints/auth/login")
def logs_in(background_taks: BackgroundTasks, request: Request, credentials: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    try:
        if not credentials.password:
            raise ex.AuthenticationException("password is required.")

        if len(credentials.password) > 128:
            raise ex.AuthenticationException("password is too long.")

        ip = request.client.host # Fetching ip address that comes from particular user
        if not ip:
            raise ex.AuthenticationException("Ip Address is not found.")

        attempt_key = rate_limit.login_attempt_key(key=credentials.username)
        attempt_ip_key = rate_limit.login_attempt_ip_key(ip_key=ip)

        rate_limit.check_attempt_limit(redis=redis_client, key=attempt_key)
        rate_limit.check_ip_rate_limit(redis=redis_client, key=attempt_ip_key)

        db_user = security.authentication_user(
            db=db,
            email=credentials.username,
            password=credentials.password,
        )

        if not db_user:
            failed_attempt = rate_limit.rate_limiting(redis=redis_client, key=attempt_key)
            rate_limit.increment_ip_attempt(redis=redis_client, key=attempt_ip_key)
            if failed_attempt and int(failed_attempt) >= 5:
                raise ex.AuthenticationException("Too many request during login please retry after curr session.")
            raise ex.AuthenticationException("Invlaid user credentials.")

        rate_limit.increment_ip_attempt(redis=redis_client, key=attempt_ip_key)

        otp = email_service.generate_otp()
        if not otp:
            raise ex.AuthenticationException("Invalid otp.")
        background_taks.add_task(
            email_service.send_otp_email,
            email=credentials.username,
            username=encryption.decrypt_data(encrypted_data=db_user.name),
            otp=otp,
        )

        redis.store_otp(otp=otp, user_id=db_user.user_id) # Hashed otp.
        pre_session_authenticaion_key = redis.generate_pre_session_key()
        redis.pre_session_authentication(data={"user_id": db_user.user_id, 
            "otp": otp, 
            "attempts": 1, 
            "resend_count": 1, 
            "key": pre_session_authenticaion_key}
        )

        # Reset attempt key after the successfull loged in
        rate_limit.reset_attempt_count(redis_client, attempt_key)
        return {"status": "success", "msg": "Go Ahead for account verification with sent otp.", "pre_session_key": pre_session_authenticaion_key}
    except:
        db.rollback()
        raise 

@router.post("/api/v1/endpoints/auth/refresh_token")
def new_access_token(request: Request, response: Response):
    try:
        refresh_token = request.cookies.get("refresh_token")
        if not refresh_token:
            raise ex.AuthenticationException("there is no any refresh token.")
        payload = deps.decode_token(token=refresh_token)

        if payload.get('type') != 'refresh':
            raise ex.AuthenticationException("Invalid token type. Expected a refresh token.") 

        if not payload.get("sub"):
            raise ex.AuthenticationException("Invalid token payload. Missing 'email' claim.")

        if not redis.get_session_mapped_data(user_id=payload.get("user_id")): # it checks if the access token exist but not session id that's means the user log out.
            raise ex.AuthenticationException("Invalid refresh token")

        if not payload.get("jti") or not payload.get("session_id"):
            raise ex.AuthenticationException("Invalid token type.")

        if datetime.fromtimestamp(payload.get("exp"), tz=timezone.utc) > datetime.now(timezone.utc) + timedelta(seconds=604800): 
            raise ex.AuthenticationException("times out for new access token again login.")

        new_access_token = security.create_access_token(data={'user_id': payload.get("user_id"), 'sub': payload.get("sub"), "role": payload.get("role")})

        response.set_cookie(key="access_token", value=new_access_token, httponly=True, secure=True, samesite="lax")

        return {"status": "success", "msg": "you got new access token"}
    except JWTError:
        raise ex.AuthenticationException("Invalid refresh token.")

@router.post("/api/v1/endpoints/auth/login/resend-otp")
def resend_otp(pre_session_auth_key: str, background_taks: BackgroundTasks, db: Session = Depends(get_db)):
    pre_authentication = redis.get_pre_authenticatin(key=pre_session_auth_key)
    if not pre_authentication:
        return {"status": "Error", "msg": "Times out first verify your email first."}

    if redis.validate_otp(otp=pre_authentication.get("hashed_otp")):
        redis.delete_otp(otp=pre_authentication.get("hashed_otp"))

    if redis.get_session_mapped_data(user_id=pre_authentication.get("user_id")):
        return {"status": "success", "msg": "you already loged in."}

    key = rate_limit.resend_otp_attempt_key(user_id=pre_authentication.get("user_id"))

    db_user = crud_user.get_user_by_user_id(db=db, user_id=pre_authentication.get("user_id"))
    if not db_user:
        raise ex.AuthenticationException("The user id is incorrect.")

    new_otp = email_service.generate_otp()
    if not new_otp:
        raise ex.AuthenticationException("Invalid otp.")

    rate_limit.check_and_increment_resend_otp(
        redis=redis_client,
        user_id=db_user.user_id
    )

    redis.store_otp(otp=new_otp, user_id=db_user.user_id) 

    background_taks.add_task(
        email_service.send_otp_email,
        email=encryption.decrypt_data(encrypted_data=db_user.email),
        username=encryption.decrypt_data(encrypted_data=db_user.name),
        otp=new_otp,
    )
    redis.update_pre_session_otp(key=pre_session_auth_key, otp=new_otp)

    return {"status": "success", "msg": "Resend otp."}

@router.post("/api/v1/endpoints/auth/logout")
def logout(request: Request, response: Response):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise ex.AuthenticationException("A refresh token is required to log out.")

    payload = deps.decode_token(token=refresh_token)
    if payload.get("type") != "refresh":
        raise ex.AuthenticationException("Invalid token type. Expected a refresh token.")

    if not redis.get_session_mapped_data(user_id=payload.get("user_id")):
        raise ex.AuthenticationException("sorry the refresh token in invalid.")

    if not payload.get("session_id") or not payload.get("jti"):
        raise ex.AuthenticationException("Invalid refresh token.")

    if datetime.fromtimestamp(payload.get("exp"), tz = timezone.utc) > datetime.now(timezone.utc) + timedelta(seconds=settings.REFRESH_TOKEN_EXPIRE_TIME):
        raise ex.AuthenticationException("Refresh token expired.")
    
    redis.revoke_session(user_id=payload.get("user_id"))
    # response.delete_cookie(key="access_token", httponly=True, secure=True, samesite="lax")
    # response.delete_cookie(key="refresh_token", httponly=True, secure=True, samesite="lax")

    return {"status": "success", "message": "Logout Successfully."}

@router.post("/api/v1/endpoints/auth/forgot-password")
def forgot_password(email: str, background_task: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        db_user = crud_user.get_user(db=db, email=email)

        if db_user:

            if redis.validate_reset_token(email=email):
                redis.delete_reset_token(email=email)

            reset_token = redis.store_reset_token(email=db_user.email)

            if not reset_token:
                {"status": "error", "msg": "the reset token is not created."}

            background_task.add_task(
                email_service.send_email_reset_password,
                email=encryption.decrypt_data(encrypted_data=db_user.email),
                username=encryption.decrypt_data(encrypted_data=db_user.name),
                reset_token=reset_token
            )

        return {"message": "If the account exists, password reset instructions will be sent."}

    except:
        db.rollback()
        raise 

@router.post("/api/v1/endpoints/auth/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(payload_reset: user_schema.UserResetPassword, db: Session = Depends(get_db)):
    try:
        # Hash the incoming raw token to match the redis key
        
        # update the use password
        # new_hashed_password = security.get_hash_password(payload_reset.password)
        # stmt = sq.update(User.User).where(User.User.email == user_email).values(hashed_password=new_hashed_password)
        # db.execute(stmt)
        # db.commit()

        return {"status": "success", "message": "password has been reset successfully."}
    except:
        db.rollback()
        raise
        

@router.post("/api/v1/endpoints/auth/verify-account")
def account_verification(payload: user_schema.OtpVerificationRequest, response: Response, db: Session = Depends(get_db)):
    try:
        oTp_info = redis.get_otp(otp=encryption.hmac_hashed_data(data=payload.otp))
        if not oTp_info:
            raise ex.AuthenticationException("OTP time has been exceeded.")
        
        attempt_otp_key = rate_limit.creating_otp_attempt_key(hashed_otp=oTp_info.get("otp"))
        rate_limit.check_otp_rate_limit(redis=redis_client, key=attempt_otp_key)
                  
        hashed_otp = encryption.hmac_hashed_data(data=payload.otp) # user provided otp first hash then compare against.
        if oTp_info.get("otp") != hashed_otp:
            failed_attempt = rate_limit.increment_otp_attempt(redis=redis_client, key=attempt_otp_key)
            if failed_attempt >= 5:
                raise ex.AuthenticationException("Too many incorrect OTP attempts. Try again after the rate-limit period.")
            raise ex.AuthenticationException("Invalid OTP.")

        rate_limit.reset_late_limit_on_otp(redis=redis_client, key=attempt_otp_key)

        db_user = crud_user.get_user_by_user_id(db=db, user_id=oTp_info.get("user_id"))
        if not db_user.is_verified and oTp_info.get("otp") == hashed_otp:
            stmt = sq.update(User.User).where(User.User.email == db_user.email).values(is_verified=True)
            db.execute(stmt)
            db.commit()

        # Creating a session id and store them in redis
        session_id = redis.generate_session_id()
        session_ttl = settings.REFRESH_TOKEN_EXPIRE_TIME

        redis.store_session(session_id=session_id, session_ttl=session_ttl, user=db_user)

        # Creating a access and refresh token after account verification
        access_token = security.create_access_token(data={'user_id': db_user.user_id, 'session_id': session_id,'sub': encryption.decrypt_data(encrypted_data=db_user.email), 'role': db_user.role})
        refresh_token = security.create_refresh_token(data={'user_id': db_user.user_id, 'session_id': session_id,'sub': encryption.decrypt_data(encrypted_data=db_user.email), 'role': db_user.role})

        response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="lax", expires=settings.ACCESS_TOKEN_EXPIRE_TIME)
        response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="lax", max_age=settings.REFRESH_TOKEN_EXPIRE_TIME)
        
        if oTp_info.get("otp"):
            redis.delete_otp(otp=hashed_otp)
        
        if not redis.remove_pre_authentication(key=payload.pre_session_auth_key): # the frontend can provide this pre_session_auth_key.
            raise ex.AuthenticationException("removing pre authentication is not happening.")
        
        if rate_limit.validating_resend_otp_attempt(redis=redis_client, user_id=db_user.user_id):
            rate_limit.delete_resend_otp_attempt(redis=redis_client, user_id=db_user.user_id)
        
        return {"status": "Success", "msg": "Successfully you account is verified!"}
    except:
        db.rollback()
        raise


@router.post("/api/v1/endpoints/auth/sign-up/email-verification/")
def email_verification(otp: str):
    pass



# Adding a Social Login Endpoint
@router.post("/api/v1/endpoints/auth/social-login/{provider}")
def social_login(provider: str, token: str, db: Session = Depends(get_db)):

    pass