from datetime import datetime, timezone
from uuid import UUID
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

SYSTEM_VERSION = "deepfake-lab-v1"


class MetadataBuildError(Exception):
    pass


def build_metadata(video_id: UUID, db: Session) -> dict:
    """
    Bangun metadata ringkas dan simpan ke blockchain_records.
    Mensyaratkan review sudah selesai sebelum bisa dipanggil.
    """
    video_data = _get_video_full_data(video_id, db)

    if video_data is None:
        raise MetadataBuildError(f"Video dengan video_id={video_id} tidak ditemukan.")

    if not video_data.get("reviewer_decision"):
        raise MetadataBuildError(
            "Metadata belum bisa dibuat karena reviewer_decision belum tersedia. "
            "Lakukan human-in-the-loop review terlebih dahulu."
        )

    metadata = {
        "video_id": str(video_data["video_id"]),
        "cid": video_data["cid"],
        "sha256": video_data["sha256"],
        "detector_label": video_data["detector_label"],
        "confidence": float(video_data["confidence"]) if video_data["confidence"] is not None else None,
        "reviewer_decision": video_data["reviewer_decision"],
        "reviewer_note": video_data["reviewer_note"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "system_version": SYSTEM_VERSION,
    }

    _validate_metadata_size(metadata)
    _save_blockchain_record(video_id, metadata, db)

    return metadata


def _get_video_full_data(video_id: UUID, db: Session) -> dict | None:
    result = db.execute(
        text("""
            SELECT
                v.video_id,
                v.cid,
                v.sha256,
                d.label       AS detector_label,
                d.confidence,
                r.reviewer_decision,
                r.reviewer_note
            FROM videos v
            LEFT JOIN detection_results d ON v.video_id = d.video_id
            LEFT JOIN reviews r           ON v.video_id = r.video_id
            WHERE v.video_id = :video_id
            ORDER BY
                d.created_at DESC NULLS LAST,
                r.created_at DESC NULLS LAST
            LIMIT 1;
        """),
        {"video_id": str(video_id)},
    ).mappings().first()

    return dict(result) if result else None


def _save_blockchain_record(video_id: UUID, metadata: dict, db: Session) -> None:
    db.execute(
        text("""
            INSERT INTO blockchain_records (
                video_id,
                metadata_json,
                status,
                created_at
            )
            VALUES (
                :video_id,
                CAST(:metadata_json AS JSONB),
                :status,
                CURRENT_TIMESTAMP
            );
        """),
        {
            "video_id": str(video_id),
            "metadata_json": json.dumps(metadata),
            "status": "metadata_built",
        },
    )
    db.commit()


def _validate_metadata_size(metadata: dict) -> None:
    size = len(json.dumps(metadata, separators=(",", ":")).encode("utf-8"))
    max_bytes = 500

    if size > max_bytes:
        raise MetadataBuildError(
            f"Ukuran metadata terlalu besar: {size} bytes. "
            f"Rekomendasi lab: maksimal {max_bytes} bytes. "
            "Ringkas reviewer_note atau gunakan hash/reference saja."
        )
