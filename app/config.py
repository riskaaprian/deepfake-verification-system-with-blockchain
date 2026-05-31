from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # =========================
    # APP CONFIG
    # =========================
    app_name: str = "Deepfake Verification Lab"
    app_version: str = "0.1.0"
    app_env: str = "lab"
    app_debug: bool = True

    # =========================
    # FASTAPI
    # =========================
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # =========================
    # POSTGRESQL
    # =========================
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "deepfake_lab"
    postgres_user: str = "deepfake_user"
    postgres_password: str = "deepfake_password"

    database_url: str = (
        "postgresql://deepfake_user:deepfake_password@postgres:5432/deepfake_lab"
    )

    # =========================
    # IPFS
    # =========================
    ipfs_api_url: str = "http://ipfs:5001"
    ipfs_gateway_url: str = "http://localhost:8080/ipfs"

    # =========================
    # SOLANA
    # =========================
    solana_rpc_url: str = "https://api.devnet.solana.com"
    solana_private_key: str = ""

    # =========================
    # UPLOAD
    # =========================
    max_upload_size_mb: int = 200
    allowed_video_types: str = "video/mp4,video/quicktime,video/x-msvideo"

    # =========================
    # REVIEW
    # =========================
    reviewer_token: str = "change-this-lab-token"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    def allowed_video_type_list(self) -> List[str]:
        return [
            item.strip()
            for item in self.allowed_video_types.split(",")
            if item.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()