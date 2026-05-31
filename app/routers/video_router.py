import os
import shutil
from uuid import uuid4

import psycopg2.extras
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import get_settings
from app.core.database import get_connection
from app.schemas.video_schema import VideoUploadResponse
from app.services.hash_service import calculate_sha256
from app.services.ipfs_service import IPFSUploadError, upload_file_to_ipfs

settings = get_settings()

router = APIRouter(prefix="/videos", tags=["Videos"])


@router.post("/upload", response_model=VideoUploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """
    Upload video pipeline:
    1. Simpan file ke storage/uploaded
    2. Hitung SHA-256
    3. Upload ke IPFS Kubo
    4. Simpan metadata ke PostgreSQL
    """
    video_id = uuid4()
    os.makedirs(settings.STORAGE_UPLOAD_DIR, exist_ok=True)

    original_filename = file.filename or "uploaded_video"
    ext = os.path.splitext(original_filename)[1]
    stored_filename = f"{video_id}{ext}"
    file_path = os.path.join(settings.STORAGE_UPLOAD_DIR, stored_filename)

    try:
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)

        file_size = os.path.getsize(file_path)
        sha256_hash = calculate_sha256(file_path)

        ipfs_result = await upload_file_to_ipfs(file_path)
        ipfs_cid = ipfs_result["cid"]
        ipfs_gateway_url = ipfs_result["gateway_url"]

        with get_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    INSERT INTO videos (
                        video_id, original_filename, stored_filename,
                        file_path, size_bytes, content_type,
                        sha256, cid, ipfs_gateway_url,
                        status, detection_status, review_status, blockchain_status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        str(video_id), original_filename, stored_filename,
                        file_path, file_size, file.content_type,
                        sha256_hash, ipfs_cid, ipfs_gateway_url,
                        "uploaded", "not_started", "pending", "not_submitted",
                    ),
                )
            conn.commit()

        return VideoUploadResponse(
            video_id=video_id,
            original_filename=original_filename,
            sha256_hash=sha256_hash,
            ipfs_cid=ipfs_cid,
            ipfs_gateway_url=ipfs_gateway_url,
            status="uploaded",
            message="Video berhasil diupload, dikirim ke IPFS, dan metadata disimpan ke PostgreSQL.",
        )

    except IPFSUploadError as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=502, detail=f"Upload ke IPFS gagal: {str(exc)}")

    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Error saat upload video: {str(exc)}")
