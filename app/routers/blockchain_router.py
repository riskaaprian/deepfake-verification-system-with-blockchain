from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.metadata_service import MetadataBuildError, build_metadata
from app.services.solana_service import SolanaServiceError, submit_video_metadata_to_solana

router = APIRouter(prefix="/blockchain", tags=["Blockchain"])


@router.post("/{video_id}/submit")
def submit_to_solana(video_id: UUID, db: Session = Depends(get_db)):
    """
    Submit metadata video ke Solana devnet via Memo Program.

    Pipeline lengkap dalam satu endpoint:
    1. Validasi video ada dan sudah direview
    2. Cek apakah sudah pernah disubmit (idempoten)
    3. Build metadata ringkas dari data video + deteksi + review
    4. Kirim ke Solana devnet
    5. Simpan tx_signature, fee, dan explorer_url ke blockchain_records

    Prasyarat: video harus sudah melalui:
      POST /videos/{video_id}/detect
      POST /reviews/{video_id}/decision
    """
    # ── 1. Validasi video ─────────────────────────────────────────────────────
    video = db.execute(
        text("SELECT video_id, status FROM videos WHERE video_id = :video_id"),
        {"video_id": str(video_id)},
    ).mappings().first()

    if not video:
        raise HTTPException(
            status_code=404,
            detail=f"Video dengan id {video_id} tidak ditemukan.",
        )

    if video["status"] != "reviewed":
        raise HTTPException(
            status_code=400,
            detail=(
                f"Video belum dapat disubmit (status saat ini: '{video['status']}'). "
                "Pastikan sudah menjalankan detect → review terlebih dahulu:\n"
                "  POST /videos/{video_id}/detect\n"
                "  POST /reviews/{video_id}/decision"
            ),
        )

    # ── 2. Cek idempoten — sudah pernah disubmit ─────────────────────────────
    submitted = db.execute(
        text("""
            SELECT transaction_signature, explorer_url, transaction_fee_lamports, submitted_at
            FROM blockchain_records
            WHERE video_id = :video_id AND status = 'submitted'
            ORDER BY submitted_at DESC
            LIMIT 1
        """),
        {"video_id": str(video_id)},
    ).mappings().first()

    if submitted:
        return {
            "video_id": str(video_id),
            "status": "already_submitted",
            "tx_signature": submitted["transaction_signature"],
            "explorer_url": submitted["explorer_url"],
            "fee_lamports": submitted["transaction_fee_lamports"],
            "submitted_at": submitted["submitted_at"],
            "message": "Metadata video ini sudah pernah dikirim ke Solana devnet.",
        }

    # ── 3. Build metadata ─────────────────────────────────────────────────────
    try:
        build_metadata(video_id, db)
    except MetadataBuildError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # ── 4. Submit ke Solana ───────────────────────────────────────────────────
    try:
        result = submit_video_metadata_to_solana(db, str(video_id))

        return {
            "video_id": str(video_id),
            "status": result["status"],
            "tx_signature": result["tx_signature"],
            "explorer_url": result["explorer_url"],
            "fee_lamports": result["fee_lamports"],
            "fee_sol": result["fee_sol"],
            "memo_size_bytes": result["memo_size_bytes"],
            "message": "Metadata berhasil dikirim ke Solana devnet.",
        }

    except SolanaServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error tidak terduga saat mengirim ke Solana: {str(exc)}",
        )


@router.post("/{video_id}/metadata")
def inspect_metadata(video_id: UUID, db: Session = Depends(get_db)):
    """
    Build dan tampilkan metadata yang akan dikirim ke Solana tanpa mengirimnya.
    Berguna untuk inspeksi ukuran memo dan isi metadata sebelum submit.
    """
    try:
        metadata = build_metadata(video_id, db)
        return {
            "success": True,
            "message": "Preview metadata berhasil dibuat.",
            "memo_size_bytes": len(
                __import__("json").dumps(metadata, separators=(",", ":")).encode()
            ),
            "data": metadata,
        }
    except MetadataBuildError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/fees/estimate")
def estimate_fee():
    """Estimasi biaya transaksi Solana devnet (simulasi untuk lab)."""
    estimated_lamports = 5000
    return {
        "success": True,
        "message": "Estimasi fee transaksi Solana devnet.",
        "data": {
            "network": "solana-devnet",
            "estimated_lamports": estimated_lamports,
            "estimated_sol": estimated_lamports / 1_000_000_000,
            "note": "Nilai simulasi. Integrasi nyata membaca fee dari Solana RPC.",
        },
    }
