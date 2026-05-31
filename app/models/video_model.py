import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Video(Base):
    __tablename__ = "videos"

    video_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    original_filename = Column(String, nullable=False)
    stored_filename = Column(String, nullable=False)
    content_type = Column(String)
    file_path = Column(Text, nullable=False)
    size_bytes = Column(BigInteger)
    sha256 = Column(String, nullable=False, unique=True)
    cid = Column(String, unique=True)
    ipfs_gateway_url = Column(Text)

    status = Column(String(50), nullable=False, default="uploaded")
    detection_status = Column(String(50), nullable=False, default="not_started")
    detection_label = Column(String)
    detection_score = Column(Numeric(5, 4))
    detection_message = Column(Text)
    review_status = Column(String(50), nullable=False, default="pending")
    review_decision = Column(String)
    reviewer_notes = Column(Text)
    blockchain_status = Column(String(50), nullable=False, default="not_submitted")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
