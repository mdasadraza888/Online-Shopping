import hashlib
from fastapi import HTTPException, status, Request
from redis import Redis

#-----------Rate limiting on sign up---------------#
def signup_attempt_key(hashed_email: str) -> str:
    return f"rate_limit:signup:email:{hashed_email}"

def rate_limiting_on_sign_up(redis: Redis, hashed_email: str, window: int = 900) -> int:
    key = signup_attempt_key(hashed_email=hashed_email)
    with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        result = pipe.execute()

    return int(result[0])

def check_sign_up_attempt_key(redis: Redis, hashed_email: str, limit: int = 3) -> None:
    key = signup_attempt_key(hashed_email=hashed_email)
    attempts = redis.get(key)

    if attempts is not None and int(attempts) >= limit:
        ttl = redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="too many request during sign up.",
            headers={"Retry-After": str(max(ttl, 1))}
        )

def deleting_sign_up_rate_limit(redis: Redis, hashed_email: str) -> bool:
    key = signup_attempt_key(hashed_email=hashed_email)
    return bool(redis.delete(key))

#-----------This is created for only login------------#
def login_attempt_key(key: str) -> str:
    key_hash = hashlib.sha256(key.strip().casefold().encode("utf-8")).hexdigest()
    return f"rate_limit:login_attempts:{key_hash}"


def rate_limiting(redis: Redis, key: str, window: int = 900) -> int:
    with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        result = pipe.execute()

    return int(result[0])


def check_attempt_limit(redis: Redis, key: str, limit: int = 5) -> None:
    attempts = redis.get(key)

    if attempts is not None and int(attempts) >= limit:
        ttl = redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts, try again later!",
            headers={"Retry-After": str(max(ttl, 1))},
        )


def reset_attempt_count(redis: Redis, key: str) -> None:
    redis.delete(key)

#------------Here for Ip Address------------#
def login_attempt_ip_key(ip_key: str):
    hashed_ip = hashlib.sha256(data=ip_key.encode("utf-8")).hexdigest()
    return f"rate_limit:login:ip{hashed_ip}"

def increment_ip_attempt(redis: Redis, key: str, window: int = 900) -> int:
    with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        result = pipe.execute()

    return int(result[0])

def check_ip_rate_limit(redis: Redis, key: str, limit: int = 20, window: int = 900):
    attempts = redis.get(key)

    if attempts and int(attempts) >= limit:
        ttl = redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login requests. Try again later.",
            headers={
                "Retry-After": str(max(ttl, 1))
            },
        )

    return key

def delete_ip_rate_limit(redis: Redis, key: str):
    redis.delete(key)


#-----------Rate limiting on Account verification(OTP)--------------#

def creating_otp_attempt_key(hashed_otp: str):
    return f"rate_limit:account_verification:otp:{hashed_otp}"

def increment_otp_attempt(redis: Redis, key: str, window: int = 300):

    with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        result = pipe.execute()

    return int(result[0])

def check_otp_rate_limit(redis: Redis, key: str, limit: int = 5):

    attempts = redis.get(key)

    if attempts and int(attempts) >= limit:
        ttl = redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts during verification",
            headers={
                "Retry-After": str(max(ttl, 1))
            }
        )

    return key

def reset_late_limit_on_otp(redis: Redis, key: str) -> None:
    redis.delete(key)


#------------Rate limiting on Resend otp-------------#
def resend_otp_attempt_key(user_id: str) -> str:
    return f"rate_limit:resend_otp:v2:{user_id}"

def check_and_increment_resend_otp(
    redis: Redis,
    user_id: int,
    limit: int = 3,
    window: int = 900,
) -> None:
    key = resend_otp_attempt_key(user_id)

    # Increment and set the expiry atomically, so concurrent requests
    # cannot all pass a separate "check then increment".
    script = """
    local count = redis.call('INCR', KEYS[1])
    if count == 1 then
        redis.call('EXPIRE', KEYS[1], ARGV[1])
    end
    return count
    """
    attempts = int(redis.eval(script, 1, key, window))

    if attempts > limit:
        ttl = redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many resend OTP requests. Try again later.",
            headers={"Retry-After": str(max(ttl, 1))},
        )

def delete_resend_otp_attempt(redis: Redis, user_id) -> bool:
    key = resend_otp_attempt_key(user_id=user_id)
    return bool(redis.delete(key))

def validating_resend_otp_attempt(redis: Redis, user_id: str) -> bool:
    key = resend_otp_attempt_key(user_id=user_id)
    return bool(redis.exists(key))