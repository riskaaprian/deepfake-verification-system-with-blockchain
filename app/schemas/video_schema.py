from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None


class DetectionStatus(str, Enum):
    not_started = "not_started"
    completed = "completed"
    failed = "failed"


class DetectionLabel(str, Enum):
    likely_real = "likely_real"
    suspected_deepfake = "suspected_deepfake"


class ReviewDecision(str, Enum):
    real = "real"
    fake = "fake"
    uncertain = "uncertain"


class ReviewDecisionRequest(BaseModel):
    decision: ReviewDecision = Field(
        ...,
        description="Keputusan reviewer: real, fake, atau uncertain"
    )
    notes: Optional[str] = Field(
        default=None,
        description="Catatan reviewer terhadap hasil deteksi"
    )


class BlockchainSubmitResponse(BaseModel):
    video_id: UUID
    cid: str
    sha256_hash: str
    network: str
    tx_signature: str
    status: str


class FeeEstimateResponse(BaseModel):
    network: str
    estimated_lamports: int
    estimated_sol: float
    message: str


class VideoMetadataResponse(BaseModel):
    video_id: UUID
    original_filename: str
    stored_filename: str
    content_type: Optional[str]
    file_path: str
    sha256_hash: str
    cid: Optional[str]
    detection_status: str
    detection_label: Optional[str]
    detection_confidence: Optional[float]
    review_status: str
    review_decision: Optional[str]
    blockchain_status: str
    blockchain_tx_signature: Optional[str]

class VideoUploadResponse(BaseModel):
    video_id: UUID
    original_filename: str
    sha256_hash: str
    ipfs_cid: Optional[str] = None
    ipfs_gateway_url: Optional[str] = None
    status: str
    message: str