from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.review_schema import ReviewDecisionRequest, ReviewDecisionResponse
from app.services.review_service import save_reviewer_decision

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post(
    "/{video_id}/decision",
    response_model=ReviewDecisionResponse,
    summary="Submit keputusan reviewer",
    description=(
        "Reviewer manusia memberikan keputusan akhir setelah dummy detector selesai. "
        "Nilai valid: confirmed_fake, confirmed_real, uncertain, rejected."
    ),
)
def submit_review_decision(
    video_id: UUID,
    payload: ReviewDecisionRequest,
    db: Session = Depends(get_db),
):
    """
    Urutan pipeline:
    1. Upload  → POST /videos/upload
    2. Detect  → POST /videos/{video_id}/detect
    3. Review  → POST /reviews/{video_id}/decision  ← endpoint ini
    4. Submit  → POST /blockchain/{video_id}/metadata + /submit
    """
    return save_reviewer_decision(
        db=db,
        video_id=str(video_id),
        reviewer_decision=payload.reviewer_decision,
        reviewer_note=payload.reviewer_note,
    )
