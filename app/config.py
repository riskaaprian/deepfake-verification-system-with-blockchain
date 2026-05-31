from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App
    app_name: str = "Deepfake Verification System - Lab"
    app_version: str = "0.1.0"
    app_env: str = "lab"
    app_debug: bool = True
    lab_mode: bool = True

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "deepfake_lab"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"

    # Optional direct database URL
    database_url: str | None = None

    # Storage
    upload_dir: str = "storage/uploaded"
    max_upload_mb: int = 200
    max_upload_size_mb: int = 200
    allowed_video_types: str = "video/mp4,video/quicktime,video/x-msvideo"

    # IPFS
    ipfs_api_url: str = "http://localhost:5001"
    ipfs_gateway_url: str = "http://localhost:8080/ipfs"

    # Solana
    solana_rpc_url: str = "https://api.devnet.solana.com"

    # Reviewer
    reviewer_token: str = "change-this-lab-token"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url

        return (
            f"postgresql://{self.postgres_user}:"
            f"{self.postgres_password}@"
            f"{self.postgres_host}:"
            f"{self.postgres_port}/"
            f"{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()