import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.database import execute_one, fetch_one
from app.services.hash_service import calculate_sha256


router = APIRouter(prefix="/videos", tags=["Videos"])

settings = get_settings()


def generate_lab_cid(sha256_hash: str) -> str:
    """
    CID dummy untuk versi lab.
    Nanti dapat diganti dengan CID asli dari IPFS Kubo.
    """

    return f"lab-cid-{sha256_hash[:32]}"


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """
    Upload video:
    1. Simpan file ke storage/uploaded
    2. Hitung SHA-256
    3. Buat CID dummy lab
    4. Simpan metadata awal ke PostgreSQL
    """

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nama file tidak valid."
        )

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    video_id = uuid4()
    safe_original_filename = Path(file.filename).name
    stored_filename = f"{video_id}_{safe_original_filename}"
    file_path = upload_dir / stored_filename

    max_size_bytes = settings.max_upload_mb * 1024 * 1024
    total_size = 0

    try:
        with file_path.open("wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > max_size_bytes:
                    buffer.close()
                    if file_path.exists():
                        file_path.unlink()

                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Ukuran file melebihi batas {settings.max_upload_mb} MB."
                    )

                buffer.write(chunk)

        sha256_hash = calculate_sha256(file_path)
        cid = generate_lab_cid(sha256_hash)

        insert_sql = """
        INSERT INTO videos (
            video_id,
            original_filename,
            stored_filename,
            content_type,
            file_path,
            sha256_hash,
            cid
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING
            video_id,
            original_filename,
            stored_filename,
            content_type,
            file_path,
            sha256_hash,
            cid,
            detection_status,
            review_status,
            blockchain_status,
            created_at;
        """

        row = execute_one(
            insert_sql,
            (
                str(video_id),
                safe_original_filename,
                stored_filename,
                file.content_type,
                str(file_path),
                sha256_hash,
                cid,
            ),
        )

        return {
            "success": True,
            "message": "Video berhasil diupload dan metadata awal berhasil disimpan.",
            "data": row,
        }

    except HTTPException:
        raise

    except Exception as exc:
        if file_path.exists():
            try:
                os.remove(file_path)
            except OSError:
                pass

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal upload video: {str(exc)}"
        )


@router.post("/{video_id}/detect")
def detect_video(video_id: str):
    """
    Deteksi deepfake dummy/model sederhana.

    Untuk versi lab:
    - Jika nilai byte awal hash genap -> suspected_deepfake
    - Jika ganjil -> likely_real

    Nanti fungsi ini bisa diganti dengan model CNN/LSTM/ViT/FaceForensics model.
    """

    video = fetch_one(
        """
        SELECT *
        FROM videos
        WHERE video_id = %s;
        """,
        (video_id,),
    )

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video tidak ditemukan."
        )

    sha256_hash = video["sha256_hash"]

    try:
        hash_prefix_value = int(sha256_hash[:2], 16)

        if hash_prefix_value % 2 == 0:
            detection_label = "suspected_deepfake"
            confidence = 0.82
            message = "Dummy detector menandai video sebagai suspected_deepfake."
        else:
            detection_label = "likely_real"
            confidence = 0.76
            message = "Dummy detector menandai video sebagai likely_real."

        update_sql = """
        UPDATE videos
        SET
            detection_status = 'completed',
            detection_label = %s,
            detection_confidence = %s,
            detection_message = %s,
            updated_at = NOW()
        WHERE video_id = %s
        RETURNING
            video_id,
            cid,
            sha256_hash,
            detection_status,
            detection_label,
            detection_confidence,
            detection_message,
            review_status,
            blockchain_status,
            updated_at;
        """

        updated = execute_one(
            update_sql,
            (
                detection_label,
                confidence,
                message,
                video_id,
            ),
        )

        return {
            "success": True,
            "message": "Deteksi deepfake dummy berhasil dijalankan.",
            "data": updated,
        }

    except Exception as exc:
        execute_one(
            """
            UPDATE videos
            SET
                detection_status = 'failed',
                detection_message = %s,
                updated_at = NOW()
            WHERE video_id = %s
            RETURNING video_id;
            """,
            (str(exc), video_id),
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Deteksi gagal: {str(exc)}"
        )