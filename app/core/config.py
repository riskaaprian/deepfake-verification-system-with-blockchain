import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Deepfake Verification System - Lab"
    app_version: str = "0.1.0"
    app_env: str = "lab"
    app_debug: bool = True
    lab_mode: bool = True

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    DATABASE_URL: str = "postgresql://deepfake_user:deepfake_password@postgres:5432/deepfake_lab"
    STORAGE_UPLOAD_DIR: str = "storage/uploaded"
    IPFS_API_URL: str = "http://ipfs:5001"
    IPFS_GATEWAY_URL: str = "http://localhost:8080/ipfs"

    solana_rpc_url: str = "https://api.devnet.solana.com"
    reviewer_token: str = "change-this-lab-token"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
