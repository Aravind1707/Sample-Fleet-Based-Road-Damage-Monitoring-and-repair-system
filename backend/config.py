from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./road.db"
    SECRET_KEY: str = "changeme"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    PREDICTION_THRESHOLD_CRITICAL: float = 0.75
    PREDICTION_THRESHOLD_HIGH: float = 0.5
    GOV_API_URL: Optional[str] = None
    GOV_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"

settings = Settings()
