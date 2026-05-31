import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Deepfake Verification System Lab"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://deepfake_user:deepfake_password@localhost:5432/deepfake_lab"
    )

    IPFS_API_URL: str = os.getenv(
        "IPFS_API_URL",
        "http://ipfs:5001"
    )

    IPFS_GATEWAY_URL: str = os.getenv(
        "IPFS_GATEWAY_URL",
        "http://localhost:8080/ipfs"
    )

    STORAGE_UPLOAD_DIR: str = os.getenv(
        "STORAGE_UPLOAD_DIR",
        "storage/uploaded"
    )

    class Config:
        env_file = ".env"


@lru_cache
def get_settings():
    return Settings()