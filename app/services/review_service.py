from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

VALID_REVIEWER_DECISIONS = {"confirmed_fake", "confirmed_real", "uncertain", "rejected"}


def save_reviewer_decision(
    db: Session,
    video_id: str,
    reviewer_decision: str,
    reviewer_note: str | None,
) -> dict:
    """
    Simpan keputusan reviewer dan perbarui status video menjadi 'reviewed'.
    Mensyaratkan deteksi sudah selesai (detection_status = completed).
    """
    if reviewer_decision not in VALID_REVIEWER_DECISIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Nilai reviewer_decision tidak valid.",
                "allowed_values": sorted(VALID_REVIEWER_DECISIONS),
            },
        )

    video = db.execute(
        text("""
            SELECT video_id, detection_status
            FROM videos
            WHERE video_id = :video_id
        """),
        {"video_id": video_id},
    ).mappings().first()

    if video is None:
        raise HTTPException(
            status_code=404,
            detail=f"Video dengan id {video_id} tidak ditemukan.",
        )

    if video["detection_status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=(
                "Deteksi belum selesai. "
                "Jalankan POST /videos/{video_id}/detect terlebih dahulu."
            ),
        )

    review_id = uuid4()

    db.execute(
        text("""
            INSERT INTO reviews (id, video_id, reviewer_decision, reviewer_note, created_at)
            VALUES (:id, :video_id, :reviewer_decision, :reviewer_note, CURRENT_TIMESTAMP)
        """),
        {
            "id": str(review_id),
            "video_id": video_id,
            "reviewer_decision": reviewer_decision,
            "reviewer_note": reviewer_note,
        },
    )

    db.execute(
        text("""
            UPDATE videos
            SET
                status          = 'reviewed',
                review_status   = 'completed',
                review_decision = :reviewer_decision,
                reviewer_notes  = :reviewer_note,
                updated_at      = NOW()
            WHERE video_id = :video_id
        """),
        {
            "video_id": video_id,
            "reviewer_decision": reviewer_decision,
            "reviewer_note": reviewer_note,
        },
    )

    db.commit()

    return {
        "video_id": video_id,
        "reviewer_decision": reviewer_decision,
        "reviewer_note": reviewer_note,
        "status": "reviewed",
        "message": "Keputusan reviewer berhasil disimpan",
    }
