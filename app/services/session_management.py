import secrets
import redis
from datetime import datetime, timezone

from app.core.config import settings

r = redis.Redis(host=settings.REDIS_HOST, 
    port=settings.REDIS_PORT, 
    db=0, 
    decode_responses=True
)

def generate_session_id():
    """Generate a secure random session ID."""
    return secrets.token_urlsafe(32)

def store_session(session_id: str, session_ttl: int, user): # Store session data in Redis with a TTL.
    """Store session data in Redis with a TTL."""
    r.hset(f"session_id:{session_id}",
        mapping={
            "user_id": str(user.id),
            "email": user.email,
            "role": user.role,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    )
    r.expire(f"session_id:{session_id}", session_ttl)

    return True


def get_session(session_id: str): # Retrieve session data from Redis.
    """Retrieve session data from Redis."""
    session_data = r.hgetall(f"session_id:{session_id}")

    if not session_data:
        return None

    return session_data

def validate_session(session_id: str): # Check whether the session id exists or not.
    """Check whether the session id exists or not."""
    return r.exists(f"session_id:{session_id}")

def revoke_session(session_id: str): # Delete session data from Redis. only session id
    """Delete session data from Redis."""
    r.delete(f"session_id:{session_id}")
    return True

def revoke_all_session(session_id: str):
    """
    Delete all session data from Redis for a specific user.
    """
    session_data = get_session(session_id)
    if not session_data:
        return False

    user_id = session_data.get("user_id")
    # Find all session keys for the user
    session_keys = r.keys(f"session_id:{user_id}:*")

    # Delete all session keys for the user

    for key in session_keys:
        r.delete(key)

    """Here, i want to delete all session id for a specific user. suppose user has 3 session id and all id are loged by different device. 
    so when user logout from one device then all session id should be deleted from redis. so that user will be logged out from all devices.
    """

    
    return True