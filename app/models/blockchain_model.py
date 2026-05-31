import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.database import Base


class BlockchainRecord(Base):
    __tablename__ = "blockchain_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    video_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    metadata_json = Column(JSONB, nullable=False)
    transaction_signature = Column(String, unique=True)
    transaction_fee_lamports = Column(BigInteger)
    explorer_url = Column(Text)
    status = Column(String(50), nullable=False, default="pending")
    error_message = Column(Text)
    submitted_at = Column(DateTime)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
