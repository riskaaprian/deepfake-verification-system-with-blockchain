from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ReviewerDecision(str, Enum):
    confirmed_fake = "confirmed_fake"
    confirmed_real = "confirmed_real"
    uncertain = "uncertain"
    rejected = "rejected"


class ReviewDecisionRequest(BaseModel):
    reviewer_decision: ReviewerDecision = Field(
        ...,
        description="Keputusan reviewer: confirmed_fake, confirmed_real, uncertain, rejected",
    )
    reviewer_note: Optional[str] = Field(
        default=None,
        description="Catatan reviewer terhadap hasil deteksi (opsional)",
    )


class ReviewDecisionResponse(BaseModel):
    video_id: str
    reviewer_decision: str
    reviewer_note: Optional[str] = None
    status: str
    message: str
