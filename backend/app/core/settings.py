from pydantic_settings import BaseSettings
from pydantic import AnyUrl
from typing import Optional, List

class Settings(BaseSettings):
    app_name: str = "bookrec-backend"
    environment: str = "dev"
    debug: bool = True

    # Model settings
    min_ratings: int = 10

    # DB (use your app user)
    database_url: str = "postgresql+psycopg://bookrec_app:bookrec_app_pw@localhost:5432/bookrec"

    # Redis caching
    redis_url: str = "redis://localhost:6379/0"

    # CORS for frontend
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- NEW: auth / JWT config ---
    jwt_secret_key: str = "dev-secret-change-me"   # override in .env / docker
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = 60

    admin_username: str = "admin"
    admin_password: str = "admin123"

    class Config:
        env_prefix = "BOOKREC_"
        env_file = ".env"
        extra = "ignore"

settings = Settings()
