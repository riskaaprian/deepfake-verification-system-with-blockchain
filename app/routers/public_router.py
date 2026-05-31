from fastapi import APIRouter, HTTPException, status

from app.core.database import fetch_one
from app.schemas.public_schema import LAB_NOTICE, PublicVerificationResponse

router = APIRouter(prefix="/public", tags=["Public Verification"])

# LATERAL JOIN memastikan satu baris terbaru dari setiap tabel terkait.
# Tidak mengambil data dari kolom denormalized di tabel videos agar tetap sinkron
# dengan tabel sumber aslinya (detection_results, reviews, blockchain_records).
_VERIFY_QUERY = """
    SELECT
        v.cid,
        v.sha256,
        v.status,
        d.label         AS detection_label,
        d.confidence    AS detection_confidence,
        d.method        AS detection_method,
        r.reviewer_decision,
        r.reviewer_note,
        b.transaction_signature,
        b.explorer_url,
        b.submitted_at  AS verified_at
    FROM videos v

    LEFT JOIN LATERAL (
        SELECT label, confidence, method
        FROM detection_results
        WHERE video_id = v.video_id
        ORDER BY created_at DESC
        LIMIT 1
    ) d ON true

    LEFT JOIN LATERAL (
        SELECT reviewer_decision, reviewer_note
        FROM reviews
        WHERE video_id = v.video_id
        ORDER BY created_at DESC
        LIMIT 1
    ) r ON true

    LEFT JOIN LATERAL (
        SELECT transaction_signature, explorer_url, submitted_at
        FROM blockchain_records
        WHERE video_id = v.video_id AND status = 'submitted'
        ORDER BY submitted_at DESC
        LIMIT 1
    ) b ON true

    WHERE {where_col} = %s
"""


def _build_response(row: dict) -> dict:
    return {
        "cid": row["cid"],
        "sha256": row["sha256"],
        "video_status": row["status"],
        "detection": {
            "label": row["detection_label"],
            "confidence": (
                round(float(row["detection_confidence"]), 4)
                if row["detection_confidence"] is not None
                else None
            ),
            "method": row["detection_method"],
        },
        "review": {
            "decision": row["reviewer_decision"],
            "note": row["reviewer_note"],
        },
        "blockchain": {
            "transaction_signature": row["transaction_signature"],
            "explorer_url": row["explorer_url"],
        },
        "verified_at": row["verified_at"],
        "lab_notice": LAB_NOTICE,
    }


@router.get(
    "/verify/{cid}",
    response_model=PublicVerificationResponse,
    summary="Verifikasi video berdasarkan CID IPFS",
)
def verify_by_cid(cid: str):
    """
    Endpoint publik untuk memverifikasi hasil analisis video.
    Tidak memerlukan autentikasi.

    Menampilkan:
    - SHA-256 dan CID video
    - Hasil dummy detector (label + confidence)
    - Keputusan reviewer manusia
    - Transaction signature Solana devnet
    """
    row = fetch_one(_VERIFY_QUERY.format(where_col="v.cid"), (cid,))
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="CID tidak ditemukan pada sistem verifikasi lab.",
        )
    return _build_response(row)


@router.get(
    "/verify/hash/{sha256}",
    response_model=PublicVerificationResponse,
    summary="Verifikasi video berdasarkan SHA-256",
)
def verify_by_hash(sha256: str):
    """
    Endpoint publik untuk memverifikasi hasil analisis video menggunakan hash SHA-256.
    Berguna jika CID IPFS tidak tersedia.
    """
    row = fetch_one(_VERIFY_QUERY.format(where_col="v.sha256"), (sha256,))
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hash tidak ditemukan pada sistem verifikasi lab.",
        )
    return _build_response(row)
