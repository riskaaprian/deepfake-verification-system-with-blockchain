from fastapi import FastAPI

from app.config import get_settings
from app.database import get_connection


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Deepfake Verification System Lab API"
)


@app.get("/")
def root():
    return {
        "message": "Deepfake Verification System Lab API",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "deepfake-lab-api",
        "message": "FastAPI is running"
    }


@app.get("/health/db")
def health_check_db():
    try:
        conn = get_connection()
        conn.close()

        return {
            "status": "ok",
            "database": "connected"
        }

    except Exception as e:
        return {
            "status": "error",
            "database": "not connected",
            "detail": str(e)
        }