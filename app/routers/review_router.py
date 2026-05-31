from fastapi import APIRouter, HTTPException, status

from app.database import execute_one, fetch_one
from app.schemas.video_schema import ReviewDecisionRequest


router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("/{video_id}/decision")
def submit_review_decision(video_id: str, payload: ReviewDecisionRequest):
    """
    Reviewer memberi keputusan akhir terhadap video.

    Keputusan:
    - real
    - fake
    - uncertain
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

    if video["detection_status"] != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deteksi belum selesai. Jalankan endpoint /videos/{video_id}/detect terlebih dahulu."
        )

    update_sql = """
    UPDATE videos
    SET
        review_status = 'completed',
        review_decision = %s,
        reviewer_notes = %s,
        updated_at = NOW()
    WHERE video_id = %s
    RETURNING
        video_id,
        cid,
        sha256_hash,
        detection_status,
        detection_label,
        detection_confidence,
        review_status,
        review_decision,
        reviewer_notes,
        blockchain_status,
        updated_at;
    """

    updated = execute_one(
        update_sql,
        (
            payload.decision.value,
            payload.notes,
            video_id,
        ),
    )

    return {
        "success": True,
        "message": "Keputusan reviewer berhasil disimpan.",
        "data": updated,
    }