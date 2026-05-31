from fastapi import FastAPI

from app.config import get_settings
from app.database import init_db
from app.routers.video_router import router as video_router
from app.routers.review_router import router as review_router
from app.routers.blockchain_router import router as blockchain_router
from app.routers.public_router import router as public_router


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
Deepfake Verification System versi lab.

Alur utama:
1. Upload video
2. Simpan video sementara
3. Hitung SHA-256
4. Simpan metadata ke PostgreSQL
5. Jalankan deteksi deepfake dummy
6. Reviewer memberi keputusan
7. Submit metadata ke blockchain lab simulation
8. Publik melakukan verifikasi berdasarkan CID
""",
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "success": True,
        "message": "Deepfake Verification System Lab API is running.",
        "data": {
            "app_name": settings.app_name,
            "version": settings.app_version,
            "lab_mode": settings.lab_mode,
        },
    }


app.include_router(video_router)
app.include_router(review_router)
app.include_router(blockchain_router)
app.include_router(public_router)