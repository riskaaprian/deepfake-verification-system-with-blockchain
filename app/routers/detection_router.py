from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.deepfake_model import DetectionResult
from app.services.deepfake_service import deepfake_detector

router = APIRouter(prefix="/videos", tags=["Detection"])


@router.post("/{video_id}/detect")
def detect_deepfake(video_id: UUID, db: Session = Depends(get_db)):
    """
    Jalankan dummy deepfake detector untuk video tertentu.

    Urutan pipeline:
    1. Upload  → POST /videos/upload
    2. Detect  → POST /videos/{video_id}/detect  ← endpoint ini
    3. Review  → POST /reviews/{video_id}/decision
    4. Submit  → POST /blockchain/{video_id}/metadata + /submit
    """
    video = db.execute(
        text("SELECT video_id FROM videos WHERE video_id = :video_id"),
        {"video_id": str(video_id)},
    ).mappings().first()

    if not video:
        raise HTTPException(
            status_code=404,
            detail=f"Video dengan id {video_id} tidak ditemukan.",
        )

    detection = deepfake_detector.detect(video_id)

    record = DetectionResult(
        video_id=video_id,
        label=detection["label"],
        confidence=detection["confidence"],
        method=detection["method"],
        explanation=detection["explanation"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    db.execute(
        text("""
            UPDATE videos
            SET
                status            = 'detected',
                detection_status  = 'completed',
                detection_label   = :label,
                detection_score   = :confidence,
                detection_message = :explanation,
                updated_at        = NOW()
            WHERE video_id = :video_id
        """),
        {
            "video_id": str(video_id),
            "label": record.label,
            "confidence": record.confidence,
            "explanation": record.explanation,
        },
    )
    db.commit()

    return {
        "video_id": str(video_id),
        "label": record.label,
        "confidence": record.confidence,
        "method": record.method,
        "explanation": record.explanation,
        "status": "detected",
    }
