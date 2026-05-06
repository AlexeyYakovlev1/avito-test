import os

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Basic
    APP_TITLE: str = "Room Booking"
    APP_DESCRIPTION: str = "Сервис бронирования переговорок"
    APP_API_VERSION: str = "1.0.0"

    # JWT
    JWT_SECRET_KEY: str = "super-puper-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # DB
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # Cache
    CACHE_HOST: str = os.getenv("CACHE_HOST")
    CACHE_PORT: str = os.getenv("CACHE_PORT")

settings = Settings()