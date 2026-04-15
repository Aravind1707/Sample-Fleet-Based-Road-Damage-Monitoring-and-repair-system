from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Local-first default for portability; docker-compose overrides this to Postgres.
    DATABASE_URL: str = "sqlite:///./road_damage.db"
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: str = "*"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    ALERT_EMAIL: str = ""
    GOV_API_URL: str = "https://example.gov/api/road-damage"
    YOLO_MODEL_PATH: str = "yolov8n.pt"
    DAMAGE_MODERATE_THRESHOLD: float = 70.0
    DAMAGE_CRITICAL_THRESHOLD: float = 150.0

    class Config:
        env_file = ".env"


settings = Settings()
