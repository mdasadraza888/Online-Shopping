from cryptography.fernet import Fernet
import json
import hmac
import hashlib


from app.core.config import settings


fernet = Fernet(settings.ENCRYPTION_KEY.encode("utf-8"))

def encrypt_data(data: str) -> str:
    encrypted = fernet.encrypt(data.encode("utf-8"))
    return encrypted.decode("utf-8")

def decrypt_data(encrypted_data: str) -> str:
    decrypted = fernet.decrypt(encrypted_data.encode("utf-8"))
    return decrypted.decode("utf-8")

def encrypt_multi_data(data: dict) -> str:
    # First convert the data into json format
    json_data = json.dumps(data).encode("utf-8")
    encrypted = fernet.encrypt(json_data)
    return encrypted.decode("utf-8")


def decrypt_multi_data(encrypted_data: str) -> dict:
    decrypted = fernet.decrypt(encrypted_data)
    dict_data = json.loads(decrypted.decode("utf-8"))
    return dict_data

# Start to implement hmac form here

def hmac_hashed_data(data: str) -> str:
    normalized_data = data.strip().lower()

    return hmac.new(
        settings.HMAC_SECRET_KEY.encode("utf-8"),
        normalized_data.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()