import json
import os
import time
from decimal import Decimal
from typing import Any, Dict

from solana.rpc.api import Client
from solana.rpc.types import TxOpts
from solders.instruction import Instruction
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.signature import Signature
from solders.transaction import Transaction
from sqlalchemy import text
from sqlalchemy.orm import Session

LAMPORTS_PER_SOL = Decimal("1000000000")

MEMO_PROGRAM_ID = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")


class SolanaServiceError(Exception):
    pass


class SolanaService:
    def __init__(self):
        self.rpc_url = os.getenv("SOLANA_RPC_URL", "https://api.devnet.solana.com")
        self.cluster = os.getenv("SOLANA_CLUSTER", "devnet")
        self.explorer_base_url = os.getenv(
            "SOLANA_EXPLORER_BASE_URL", "https://explorer.solana.com/tx"
        )
        self.memo_max_bytes = int(os.getenv("SOLANA_MEMO_MAX_BYTES", "500"))
        self.client = Client(self.rpc_url)
        self.payer = self._load_keypair()

    def _load_keypair(self) -> Keypair:
        """
        Mendukung 2 format env:
        - SOLANA_KEYPAIR_PATH : path ke file JSON array 64 byte dari Solana CLI
        - SOLANA_PRIVATE_KEY  : private key dalam format base58 (dari solana-keygen atau Phantom)
        """
        keypair_path = os.getenv("SOLANA_KEYPAIR_PATH")
        private_key = os.getenv("SOLANA_PRIVATE_KEY")

        if keypair_path:
            if not os.path.exists(keypair_path):
                raise SolanaServiceError(
                    f"File keypair tidak ditemukan: {keypair_path}\n"
                    "Pastikan SOLANA_KEYPAIR_PATH benar dan file dapat diakses oleh container."
                )
            with open(keypair_path, "r", encoding="utf-8") as f:
                secret = json.load(f)
            if not isinstance(secret, list) or len(secret) != 64:
                raise SolanaServiceError(
                    "Format keypair tidak valid. "
                    "Harus berupa JSON array 64 byte seperti output `solana-keygen new`."
                )
            return Keypair.from_bytes(bytes(secret))

        if private_key:
            try:
                return Keypair.from_base58_string(private_key)
            except Exception as exc:
                raise SolanaServiceError(
                    "SOLANA_PRIVATE_KEY tidak valid. "
                    "Pastikan nilainya adalah base58 string dari `solana-keygen show --outfile ...`"
                ) from exc

        raise SolanaServiceError(
            "Wallet Solana belum dikonfigurasi.\n"
            "Isi salah satu di .env:\n"
            "  SOLANA_KEYPAIR_PATH=/path/to/keypair.json   (direkomendasikan)\n"
            "  SOLANA_PRIVATE_KEY=<base58-private-key>"
        )

    def build_explorer_url(self, signature: str) -> str:
        return f"{self.explorer_base_url}/{signature}?cluster={self.cluster}"

    def validate_memo_size(self, memo_text: str) -> None:
        size = len(memo_text.encode("utf-8"))
        if size > self.memo_max_bytes:
            raise SolanaServiceError(
                f"Memo terlalu besar: {size} bytes. Maksimum: {self.memo_max_bytes} bytes."
            )

    def get_balance_lamports(self) -> int:
        return int(self.client.get_balance(self.payer.pubkey()).value)

    def send_memo_transaction(self, memo_text: str) -> Dict[str, Any]:
        """Kirim metadata sebagai Solana memo transaction. Return signature dan fee."""
        self.validate_memo_size(memo_text)

        if self.get_balance_lamports() <= 0:
            raise SolanaServiceError(
                "Saldo wallet devnet 0 lamports. Jalankan airdrop terlebih dahulu."
            )

        memo_instruction = Instruction(
            program_id=MEMO_PROGRAM_ID,
            data=memo_text.encode("utf-8"),
            accounts=[],
        )

        latest_blockhash = self.client.get_latest_blockhash().value.blockhash

        transaction = Transaction.new_signed_with_payer(
            [memo_instruction],
            self.payer.pubkey(),
            [self.payer],
            latest_blockhash,
        )

        send_response = self.client.send_transaction(
            transaction,
            opts=TxOpts(skip_preflight=False, preflight_commitment="confirmed"),
        )

        signature = str(send_response.value)
        self._wait_for_confirmation(signature)
        fee_lamports = self._get_actual_fee_lamports(signature)
        fee_sol = Decimal(fee_lamports) / LAMPORTS_PER_SOL

        return {
            "signature": signature,
            "fee_lamports": fee_lamports,
            "fee_sol": str(fee_sol),
            "explorer_url": self.build_explorer_url(signature),
            "payer": str(self.payer.pubkey()),
            "cluster": self.cluster,
        }

    def _wait_for_confirmation(
        self, signature: str, max_retries: int = 20, sleep_seconds: float = 1.5
    ) -> None:
        sig = Signature.from_string(signature)
        for _ in range(max_retries):
            result = self.client.get_signature_statuses([sig])
            status = result.value[0]
            if status is not None:
                if status.err is not None:
                    raise SolanaServiceError(f"Transaksi gagal di Solana: {status.err}")
                confirmation = str(status.confirmation_status)
                if "confirmed" in confirmation or "finalized" in confirmation:
                    return
            time.sleep(sleep_seconds)
        raise SolanaServiceError("Timeout menunggu konfirmasi transaksi Solana devnet.")

    def _get_actual_fee_lamports(self, signature: str) -> int:
        sig = Signature.from_string(signature)
        for _ in range(10):
            tx_response = self.client.get_transaction(
                sig, encoding="jsonParsed", max_supported_transaction_version=0
            )
            if tx_response.value is not None:
                meta = tx_response.value.transaction.meta
                if meta is None:
                    raise SolanaServiceError("Metadata transaksi tidak ditemukan.")
                return int(meta.fee)
            time.sleep(1.5)
        raise SolanaServiceError("Gagal membaca fee transaksi dari Solana RPC.")


def compact_json(data: Dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def submit_video_metadata_to_solana(db: Session, video_id: str) -> Dict[str, Any]:
    """
    Alur:
    1. Ambil record dari blockchain_records
    2. Pastikan status belum submitted
    3. Kirim metadata sebagai memo transaction
    4. Update record dengan signature dan fee
    """
    record = db.execute(
        text("""
            SELECT id, video_id, metadata_json, transaction_signature, status
            FROM blockchain_records
            WHERE video_id = :video_id
            ORDER BY created_at DESC
            LIMIT 1
        """),
        {"video_id": video_id},
    ).mappings().first()

    if record is None:
        raise SolanaServiceError(
            "Metadata belum tersedia di blockchain_records. "
            "Jalankan endpoint /blockchain/{video_id}/metadata terlebih dahulu."
        )

    if record["status"] == "submitted" and record["transaction_signature"]:
        return {
            "video_id": str(record["video_id"]),
            "status": "already_submitted",
            "tx_signature": record["transaction_signature"],
            "message": "Metadata video ini sudah pernah dikirim ke Solana.",
        }

    metadata = record["metadata_json"]
    if isinstance(metadata, str):
        metadata = json.loads(metadata)

    memo_text = compact_json(metadata)
    solana = SolanaService()

    try:
        tx_result = solana.send_memo_transaction(memo_text)

        db.execute(
            text("""
                UPDATE blockchain_records
                SET
                    metadata_json            = CAST(:metadata_json AS JSONB),
                    transaction_signature    = :transaction_signature,
                    explorer_url             = :explorer_url,
                    transaction_fee_lamports = :transaction_fee_lamports,
                    status                   = 'submitted',
                    error_message            = NULL,
                    submitted_at             = NOW()
                WHERE id = :record_id
            """),
            {
                "record_id": record["id"],
                "metadata_json": json.dumps(metadata),
                "transaction_signature": tx_result["signature"],
                "explorer_url": tx_result["explorer_url"],
                "transaction_fee_lamports": tx_result["fee_lamports"],
            },
        )

        db.execute(
            text("""
                UPDATE videos
                SET status = 'blockchain_submitted', updated_at = NOW()
                WHERE video_id = :video_id
            """),
            {"video_id": video_id},
        )

        db.commit()

        return {
            "video_id": video_id,
            "status": "submitted",
            "tx_signature": tx_result["signature"],
            "explorer_url": tx_result["explorer_url"],
            "fee_lamports": tx_result["fee_lamports"],
            "fee_sol": tx_result["fee_sol"],
            "payer": tx_result["payer"],
            "cluster": tx_result["cluster"],
            "memo_size_bytes": len(memo_text.encode("utf-8")),
            "memo_text": memo_text,
        }

    except Exception as exc:
        db.rollback()
        db.execute(
            text("""
                UPDATE blockchain_records
                SET status = 'failed', error_message = :error_message
                WHERE id = :record_id
            """),
            {"record_id": record["id"], "error_message": str(exc)},
        )
        db.commit()
        raise
