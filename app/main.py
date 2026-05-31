from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.database import Base, close_pool, engine, get_connection, init_pool

# Import models agar SQLAlchemy mendaftarkan tabel ke Base.metadata
from app.models import blockchain_model, deepfake_model, video_model  # noqa: F401
from app.routers import (
    blockchain_router,
    detection_router,
    public_router,
    review_router,
    video_router,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing database connection pool...")
    init_pool()
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        print("Database connection pool initialized successfully")
    except Exception as exc:
        print(f"Failed to initialize database connection pool: {exc}")
    yield
    print("Closing database connection pool...")
    close_pool()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Deepfake Verification System Lab API",
    lifespan=lifespan,
)

Base.metadata.create_all(bind=engine)

app.include_router(video_router.router)
app.include_router(detection_router.router)
app.include_router(review_router.router)
app.include_router(blockchain_router.router)
app.include_router(public_router.router)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Deepfake Verification System Lab API",
        "docs": "/docs",
        "version": settings.app_version,
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "deepfake-lab-api"}


@app.get("/health/db", tags=["Health"])
def health_check_db():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        return {"status": "error", "database": "not connected", "detail": str(exc)}
