from fastapi import APIRouter, HTTPException, status

from app.database import fetch_one


router = APIRouter(prefix="/public", tags=["Public Verification"])


@router.get("/verify/{cid}")
def verify_by_cid(cid: str):
    """
    Public verification berdasarkan CID.

    Publik dapat mengecek:
    - CID
    - SHA-256
    - hasil deteksi
    - keputusan reviewer
    - status blockchain
    - tx signature
    """

    video = fetch_one(
        """
        SELECT
            video_id,
            original_filename,
            sha256_hash,
            cid,
            detection_status,
            detection_label,
            detection_confidence,
            review_status,
            review_decision,
            blockchain_status,
            blockchain_network,
            blockchain_tx_signature,
            created_at,
            updated_at
        FROM videos
        WHERE cid = %s;
        """,
        (cid,),
    )

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="CID tidak ditemukan."
        )

    return {
        "success": True,
        "message": "Data verifikasi publik ditemukan.",
        "data": video,
    }