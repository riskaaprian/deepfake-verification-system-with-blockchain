# CLAUDE.md

Project ini adalah Deepfake Verification System versi lab/proof-of-concept.

## Tujuan sistem

Upload video
→ simpan ke IPFS
→ hitung SHA-256
→ deteksi deepfake dummy/model sederhana
→ reviewer memberi keputusan
→ metadata dikirim ke Solana devnet Memo Program
→ publik verifikasi berdasarkan CID/hash.

## Teknologi

- FastAPI Python
- PostgreSQL
- Docker Compose
- IPFS Kubo Docker
- Solana devnet
- Swagger UI

## Aturan kerja Claude

1. Jangan langsung mengubah banyak file sekaligus.
2. Selalu jelaskan rencana sebelum patch.
3. Audit dulu, baru ubah file.
4. Jangan membuat arsitektur production yang terlalu kompleks.
5. Jangan gunakan Anchor Program dulu.
6. Gunakan Solana Memo Program.
7. Jangan hardcode secret, private key, token, atau RPC key.
8. Jangan commit file .env.
9. Semua endpoint harus mudah diuji lewat Swagger UI.
10. Gunakan Bahasa Indonesia saat menjelaskan perubahan.

## Prioritas audit

1. Docker Compose
2. Environment variable
3. Koneksi PostgreSQL
4. Upload video
5. SHA-256
6. IPFS CID
7. Dummy detection
8. Reviewer decision
9. Metadata builder
10. Solana devnet submit
11. Public verification

## Folder yang harus diabaikan Claude

Jangan membaca, menganalisis, atau memproses folder berikut kecuali diminta secara eksplisit:

- .venv
- venv
- __pycache__
- .git
- storage
- storage/tmp
- storage/uploaded
- videos
- tmp
- node_modules
- dist
- build
- .pytest_cache

Jangan membuat virtual environment baru.
Jangan install dependency tanpa izin.
Jangan menjalankan command berat tanpa izin.