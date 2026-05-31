from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.database import execute_one, fetch_one


router = APIRouter(tags=["Blockchain"])


@router.post("/blockchain/{video_id}/submit")
def submit_metadata_to_blockchain(video_id: str):
    """
    Submit metadata ke blockchain.

    Untuk versi lab:
    - Belum benar-benar mengirim ke Solana devnet.
    - Endpoint ini membuat tx_signature dummy.
    - Nanti bagian ini dapat diganti dengan Solana Memo Program.
    """

    video = fetch_one(
        """
        SELECT *
        FROM videos
        WHERE video_id = %s;
        """,
        (video_id,),
    )

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video tidak ditemukan."
        )

    if video["review_status"] != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review belum selesai. Jalankan endpoint /reviews/{video_id}/decision terlebih dahulu."
        )

    if video["blockchain_status"] == "submitted":
        return {
            "success": True,
            "message": "Metadata video sudah pernah disubmit ke blockchain lab.",
            "data": {
                "video_id": video["video_id"],
                "cid": video["cid"],
                "sha256_hash": video["sha256_hash"],
                "network": video["blockchain_network"],
                "tx_signature": video["blockchain_tx_signature"],
                "status": video["blockchain_status"],
            },
        }

    tx_signature = f"devnet-memo-sim-{uuid4()}"

    blockchain_message = (
        f"DeepfakeVerification|"
        f"video_id={video['video_id']}|"
        f"cid={video['cid']}|"
        f"sha256={video['sha256_hash']}|"
        f"detection={video['detection_label']}|"
        f"review={video['review_decision']}"
    )

    update_sql = """
    UPDATE videos
    SET
        blockchain_status = 'submitted',
        blockchain_network = 'solana-devnet-lab-simulation',
        blockchain_tx_signature = %s,
        blockchain_message = %s,
        updated_at = NOW()
    WHERE video_id = %s
    RETURNING
        video_id,
        cid,
        sha256_hash,
        detection_label,
        review_decision,
        blockchain_status,
        blockchain_network,
        blockchain_tx_signature,
        blockchain_message,
        updated_at;
    """

    updated = execute_one(
        update_sql,
        (
            tx_signature,
            blockchain_message,
            video_id,
        ),
    )

    return {
        "success": True,
        "message": "Metadata berhasil disubmit ke blockchain lab simulation.",
        "data": updated,
    }


@router.get("/fees/estimate")
def estimate_blockchain_fee():
    """
    Estimasi fee blockchain untuk lab.

    Nilai ini dibuat sebagai simulasi awal.
    Pada integrasi Solana nyata, estimasi fee sebaiknya diambil dari RPC Solana devnet.
    """

    estimated_lamports = 5000
    estimated_sol = estimated_lamports / 1_000_000_000

    return {
        "success": True,
        "message": "Estimasi fee transaksi Solana devnet untuk kebutuhan lab.",
        "data": {
            "network": "solana-devnet-lab-estimate",
            "estimated_lamports": estimated_lamports,
            "estimated_sol": estimated_sol,
            "note": "Nilai ini masih simulasi. Integrasi nyata perlu membaca fee dari Solana RPC.",
        },
    }