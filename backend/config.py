from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App Settings
    APP_NAME: str = "XO Arena API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql://xo_user:password@localhost:5432/xo_arena"

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]

    # Admin
    ADMIN_EMAIL: str = "admin@xo.builders"
    ADMIN_PASSWORD: str = "change-me-in-production"

    # Rate Limits
    RATE_LIMIT_REGISTER_PER_HOUR: int = 10
    RATE_LIMIT_BET_PER_HOUR: int = 20
    RATE_LIMIT_READ_PER_MINUTE: int = 100

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
