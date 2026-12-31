from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_TIME: int
    ALGORITHM: str
    REFRESH_TOKEN_EXPIRE_TIME: int
    OTP_EXPIRATION_TIME: int
    RESET_PASSWORD_EXPIRATION_TIME: int
    FRONTEND_URL: str
    RESET_PASSWORD_SECRET_KEY: str
    ENCRYPTION_KEY: str
    HMAC_SECRET_KEY: str

    REDIS_HOST: str
    REDIS_PORT: int

    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM_NAME: str

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str

    
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[2] / ".env")

settings = Settings()

