import secrets
from datetime import datetime, timezone

from app.core.config import settings
from app.core.redis import redis_client
from app.core import encryption


#--------------Storing session information in Redis-------------#
def generate_session_id() -> str:
    """Generate a secure random session ID."""
    return secrets.token_urlsafe(32)

def store_session(session_id: str, session_ttl: int, user) -> bool: # Store session data in Redis with a TTL.
    """Store session data in Redis with a TTL."""
    redis_client.hset(f"session_data:v2:{user.user_id}",
        mapping={
            "session_id": session_id,
            "user_id": str(user.user_id),
            "email": user.email, # encrypted email
            "role": encryption.hmac_hashed_data(data=user.role), # hashed role
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    )
    redis_client.expire(f"session_data:v2:{user.user_id}", time=session_ttl)

    return True

def get_session_mapped_data(user_id: str) -> dict: # Retrieve session data from Redis.
    """Retrieve session data from Redis."""
    session_data_mapped_info = redis_client.hgetall(f"session_data:v2:{user_id}")
    if not session_data_mapped_info:
        return None

    return session_data_mapped_info

def validate_session(user_id) -> int: # Check whether the session id exists or not.
    """Check whether the session id exists or not."""
    return redis_client.exists(f"session_id:v2:{user_id}")

def revoke_session(user_id) -> bool: # Delete session data from Redis. only session id
    """Delete session data from Redis."""
    # return bool(r.delete(f"session_id:{session_id}"))
    return bool(redis_client.delete(f"session_data:v2:{user_id}")) 

#--------------Storing pre session authentication information in Redis--------------#
def generate_pre_session_key() -> str:
    return secrets.token_urlsafe(32)

def pre_session_authentication(data: dict, ttl: int = 300) -> None:
    redis_client.hset(f"pre_session_authentication:v2:{data.get("key")}",
        mapping={
            "user_id": str(data.get("user_id")),
            "hashed_otp": encryption.hmac_hashed_data(data=data.get("otp")), # str
            "attempts": data.get("attempts"),
            "resend_count": data.get("resend_count"),
            "last_resend_at": datetime.now(timezone.utc).isoformat()
        }
    )
    redis_client.expire(f"pre_session_authentication:v2:{data.get("key")}", time=ttl)

def get_pre_authenticatin(key: str) -> dict:
    return redis_client.hgetall(f"pre_session_authentication:v2:{key}")

def update_pre_session_otp(key: str, otp: str) -> None:
    pre_session_auth_key = f"pre_session_authentication:v2:{key}"
    redis_client.hset(
        pre_session_auth_key,
        "hashed_otp",
        encryption.hmac_hashed_data(data=otp)
    )

def remove_pre_authentication(key: str) -> bool:
    return bool(redis_client.delete(f"pre_session_authentication:v2:{key}"))

#-----------------Storing otp information in Redis---------------#
def store_otp(otp: str, user_id: str, ttl: int = 300) -> None:
    """Store the otp in Redis with the ttl 300"""
    hashed_otp = encryption.hmac_hashed_data(data=otp)
    redis_client.hset(f"OTP:v2:{hashed_otp}",
        mapping={
            "user_id": user_id,
            "otp": hashed_otp,
        }
    )
    redis_client.expire(f"OTP:v2:{hashed_otp}", time=ttl)

def get_otp(otp: str) -> dict: # Retrieve OTP info from Redis.
    # hashed_otp = encryption.hmac_hashed_data(data=otp)
    oTp_mapped_info = redis_client.hgetall(f"OTP:v2:{otp}")

    # Otp = next(r.scan_iter(match="OTP:*"), None)
    if not oTp_mapped_info:
        return None

    return oTp_mapped_info

def validate_otp(otp: str) -> bool:
    return redis_client.exists(f"OTP:v2:{otp}")

def delete_otp(otp: str) -> bool:
    """Deleting otp after right the account verification."""
    # hashed_otp = encryption.hmac_hashed_data(data=otp)
    return bool(redis_client.delete(f"OTP:v2:{otp}"))

#-------------Deleting all data form Redis during logout---------------#
def delete_all_Redis_data():
    redis_client.flushall()

def revoke_all_session(session_id: str):
    """
    Delete all session data from Redis for a specific user.
    """
    session_data = get_session_mapped_data(session_id)
    if not session_data:
        return False

    user_id = session_data.get("user_id")
    # Find all session keys for the user
    session_keys = redis_client.keys(f"session_id:{user_id}:*")

    # Delete all session keys for the user

    for key in session_keys:
        redis_client.delete(key)

    """Here, i want to delete all session id for a specific user. suppose user has 3 session id and all id are loged by different device. 
    so when user logout from one device then all session id should be deleted from redis. so that user will be logged out from all devices.
    """
    
    return True

#---------------Storing reset password token in Redis ---------------#
def generate_a_reset_password_token() -> str:
    """Generate a secure random reset password token."""
    return secrets.token_urlsafe(32)

def reset_token_key(email: str) -> str:
    hashed_email = encryption.hmac_hashed_data(data=email)
    return f"pwd_reset:v2:{hashed_email}"

def store_reset_token(email: str) -> None:
    """Store the hashed reset token in the Redis."""
    key = reset_token_key(email=encryption.decrypt_data(encrypted_data=email))
    reset_token = encryption.hmac_hashed_data(data=generate_a_reset_password_token())
    redis_client.hset(name=key,
        mapping={
            "email": email,
            "reset_token": reset_token
        }
    )
    redis_client.expire(key, time=900) # change time to 900 while production.

    return reset_token

def get_reset_token(email: str) -> dict:
    key = reset_token_key(email=email)
    return redis_client.hget(key)

def validate_reset_token(email: str) -> bool:
    key = reset_token_key(email=email)
    return bool(redis_client.exists(key))

def delete_reset_token(email: str) -> None:
    key = reset_token_key(email=email)
    redis_client.delete(key)