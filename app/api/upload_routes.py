"""
Upload API routes untuk video files.

Endpoints:
- POST /api/upload/video - Upload video file
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
import os
import shutil
from uuid import UUID, uuid4
import psycopg2.extras

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.connection import get_connection
from app.services.hash_service import calculate_sha256
from app.services.ipfs_service import upload_file_to_ipfs, IPFSUploadError
from app.services.deepfake_service import deepfake_detector
from app.models.deepfake_model import DetectionResult
from app.schemas.video_schema import VideoUploadResponse
from app.database import get_db

settings = get_settings()

router = APIRouter(
    prefix="/api/upload",
    tags=["Upload"]
)


@router.post("/video", response_model=VideoUploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """
    Upload video file dengan pipeline:
    1. Simpan ke storage/uploaded
    2. Hitung SHA-256
    3. Upload ke IPFS Kubo
    4. Simpan metadata ke PostgreSQL
    
    Returns:
        VideoUploadResponse dengan video_id, sha256_hash, ipfs_cid, dll
    """

    video_id = uuid4()
    os.makedirs(settings.STORAGE_UPLOAD_DIR, exist_ok=True)

    original_filename = file.filename or "uploaded_video"
    file_extension = os.path.splitext(original_filename)[1]

    stored_filename = f"{video_id}{file_extension}"
    file_path = os.path.join(settings.STORAGE_UPLOAD_DIR, stored_filename)

    try:
        # Step 1: Simpan file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(file_path)

        # Step 2: Hitung SHA-256
        sha256_hash = calculate_sha256(file_path)

        # Step 3: Upload ke IPFS
        ipfs_result = await upload_file_to_ipfs(file_path)
        ipfs_cid = ipfs_result["cid"]
        ipfs_gateway_url = ipfs_result["gateway_url"]

        # Step 4: Simpan ke PostgreSQL
        with get_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                insert_query = """
                    INSERT INTO videos (
                        video_id,
                        original_filename,
                        stored_filename,
                        file_path,
                        file_size,
                        content_type,
                        sha256_hash,
                        ipfs_cid,
                        ipfs_gateway_url,
                        status,
                        detection_status,
                        review_status,
                        blockchain_status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

                cur.execute(
                    insert_query,
                    (
                        str(video_id),
                        original_filename,
                        stored_filename,
                        file_path,
                        file_size,
                        file.content_type,
                        sha256_hash,
                        ipfs_cid,
                        ipfs_gateway_url,
                        "uploaded",
                        "not_started",
                        "pending",
                        "not_submitted"
                    )
                )
                conn.commit()

        return VideoUploadResponse(
            video_id=video_id,
            original_filename=original_filename,
            sha256_hash=sha256_hash,
            ipfs_cid=ipfs_cid,
            ipfs_gateway_url=ipfs_gateway_url,
            status="uploaded",
            message="Video berhasil diupload, disimpan ke IPFS, dan metadata tersimpan di database."
        )

    except IPFSUploadError as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=502,
            detail=f"Video uploaded tetapi gagal ke IPFS: {str(exc)}"
        )

    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=500,
            detail=f"Error saat upload video: {str(exc)}"
        )

@router.post("/{video_id}/detect")
def detect_video_deepfake(
    video_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Menjalankan dummy deepfake detector untuk video tertentu.
    """
    video_exists = db.execute(
        text("""
            SELECT video_id
            FROM videos
            WHERE video_id = :video_id
        """),
        {"video_id": str(video_id)}
    ).scalar()

    if not video_exists:
        raise HTTPException(
            status_code=404,
            detail=f"Video dengan id {video_id} tidak ditemukan."
        )

    detection = deepfake_detector.detect(video_id)

    detection_record = DetectionResult(
        video_id=video_id,
        label=detection["label"],
        confidence=detection["confidence"],
        method=detection["method"],
        explanation=detection["explanation"]
    )

    db.add(detection_record)
    db.commit()
    db.refresh(detection_record)

    db.execute(
        text("""
            UPDATE videos
            SET
                detection_status = 'completed',
                detection_label = :label,
                detection_score = :confidence,
                detection_message = :explanation,
                updated_at = NOW()
            WHERE video_id = :video_id
        """),
        {
            "video_id": str(video_id),
            "label": detection_record.label,
            "confidence": detection_record.confidence,
            "explanation": detection_record.explanation,
        }
    )
    db.commit()

    return {
        "success": True,
        "message": "Deteksi dummy selesai.",
        "data": {
            "video_id": str(video_id),
            "label": detection_record.label,
            "confidence": detection_record.confidence,
            "method": detection_record.method,
            "explanation": detection_record.explanation,
            "created_at": detection_record.created_at.isoformat(),
        }
    }