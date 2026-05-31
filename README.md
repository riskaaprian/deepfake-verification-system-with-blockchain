# Deepfake Verification System — Lab Version

> ⚠️ **PERINGATAN:** Project ini adalah **proof-of-concept laboratorium**, bukan sistem production.
> Detektor yang digunakan adalah dummy detector (tidak menggunakan model AI nyata).
> Jangan gunakan hasil verifikasi ini untuk keputusan hukum, forensik, atau konsumsi publik nyata.

---

## Daftar Isi

- [Deskripsi Project](#deskripsi-project)
- [Tujuan Laboratorium](#tujuan-laboratorium)
- [Arsitektur Sistem](#arsitektur-sistem)
- [Alur Pipeline](#alur-pipeline)
- [Struktur Folder](#struktur-folder)
- [Requirement](#requirement)
- [Konfigurasi .env](#konfigurasi-env)
- [Menjalankan dengan Docker Compose](#menjalankan-dengan-docker-compose)
- [Membuat Tabel Database](#membuat-tabel-database)
- [Panduan Pipeline Lengkap](#panduan-pipeline-lengkap)
  - [1. Upload Video](#1-upload-video)
  - [2. Jalankan Deteksi](#2-jalankan-deteksi)
  - [3. Reviewer Memberi Keputusan](#3-reviewer-memberi-keputusan)
  - [4. Submit Metadata ke Solana Devnet](#4-submit-metadata-ke-solana-devnet)
  - [5. Public Verification](#5-public-verification)
- [Pipeline Lengkap Satu Script](#pipeline-lengkap-satu-script)
- [Contoh Response API](#contoh-response-api)
- [Troubleshooting](#troubleshooting)
- [Batasan Versi Lab](#batasan-versi-lab)
- [Roadmap Pengembangan](#roadmap-pengembangan)

---

## Deskripsi Project

Deepfake Verification System Lab adalah sistem end-to-end yang membuktikan alur verifikasi video deepfake menggunakan:

- **FastAPI** sebagai backend REST API
- **PostgreSQL** sebagai database metadata
- **IPFS Kubo** sebagai penyimpanan video terdesentralisasi
- **Solana devnet** sebagai pencatatan hasil verifikasi di blockchain
- **Docker Compose** sebagai orkestrasi container

Setiap video yang diupload akan melewati pipeline: simpan ke IPFS → hitung SHA-256 → deteksi dummy → human review → kirim metadata ke Solana devnet. Publik dapat memverifikasi hasil berdasarkan CID IPFS atau SHA-256 hash.

---

## Tujuan Laboratorium

Project ini dibuat untuk **membuktikan arsitektur**, bukan menghasilkan produk siap pakai.

Tujuan spesifik:

| Tujuan | Status |
|--------|--------|
| Membuktikan alur upload → IPFS → PostgreSQL | ✅ Implemented |
| Membuktikan pipeline deteksi + human review | ✅ Implemented (dummy detector) |
| Membuktikan pengiriman metadata ke Solana devnet | ✅ Implemented |
| Membuktikan public verification berdasarkan CID/hash | ✅ Implemented |
| Menggunakan model AI deepfake yang sesungguhnya | ❌ Tidak termasuk scope lab |
| Autentikasi reviewer yang aman | ✅ Tidak termasuk scope lab |

---

## Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────┐
│                        Client / Browser                      │
│                  (Swagger UI / PowerShell / curl)            │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI (port 8000)                       │
│                                                              │
│  /videos/upload          → video_router.py                   │
│  /videos/{id}/detect     → detection_router.py               │
│  /reviews/{id}/decision  → review_router.py                  │
│  /blockchain/{id}/submit → blockchain_router.py              │
│  /public/verify/{cid}    → public_router.py                  │
└──────┬──────────────┬────────────────┬───────────────────────┘
       │              │                │
       ▼              ▼                ▼
┌──────────┐   ┌────────────┐   ┌─────────────────┐
│PostgreSQL│   │ IPFS Kubo  │   │  Solana devnet  │
│ port 5432│   │ port 5001  │   │  (public RPC)   │
│          │   │ (API)      │   │                 │
│ videos   │   │ port 8080  │   │  Memo Program   │
│ detection│   │ (gateway)  │   │                 │
│ reviews  │   └────────────┘   └─────────────────┘
│ blockchain│
│ _records │
└──────────┘
```

---

## Alur Pipeline

```
[1] POST /videos/upload
      ├── Simpan file ke storage/uploaded/
      ├── Hitung SHA-256
      ├── Upload ke IPFS Kubo → dapat CID
      └── Simpan metadata ke tabel videos
             status: "uploaded"

[2] POST /videos/{video_id}/detect
      ├── Jalankan dummy detector (random label + confidence)
      ├── Simpan hasil ke tabel detection_results
      └── Update videos: status = "detected"

[3] POST /reviews/{video_id}/decision
      ├── Reviewer memberi keputusan: confirmed_fake / confirmed_real / uncertain / rejected
      ├── Simpan ke tabel reviews
      └── Update videos: status = "reviewed"

[4] POST /blockchain/{video_id}/submit
      ├── Build metadata ringkas (cid + sha256 + label + decision)
      ├── Kirim metadata sebagai Solana Memo transaction ke devnet
      ├── Simpan tx_signature + fee ke tabel blockchain_records
      └── Update videos: status = "blockchain_submitted"

[5] GET /public/verify/{cid}
      └── JOIN 4 tabel → tampilkan hasil verifikasi publik
```

---

## Struktur Folder

```
deepfake-lab/
├── app/
│   ├── main.py                    ← FastAPI entry point
│   ├── core/
│   │   ├── config.py              ← Settings (pydantic-settings)
│   │   └── database.py            ← SQLAlchemy + psycopg2 pool + query helpers
│   ├── models/
│   │   ├── video_model.py         ← SQLAlchemy model: videos
│   │   ├── deepfake_model.py      ← SQLAlchemy model: detection_results
│   │   └── blockchain_model.py    ← SQLAlchemy model: blockchain_records
│   ├── schemas/
│   │   ├── video_schema.py        ← Pydantic: VideoUploadResponse, dll
│   │   ├── review_schema.py       ← Pydantic: ReviewDecisionRequest/Response
│   │   └── public_schema.py       ← Pydantic: PublicVerificationResponse
│   ├── routers/
│   │   ├── video_router.py        ← POST /videos/upload
│   │   ├── detection_router.py    ← POST /videos/{id}/detect
│   │   ├── review_router.py       ← POST /reviews/{id}/decision
│   │   ├── blockchain_router.py   ← POST /blockchain/{id}/submit
│   │   └── public_router.py       ← GET /public/verify/{cid}
│   └── services/
│       ├── hash_service.py        ← Hitung SHA-256
│       ├── ipfs_service.py        ← Upload ke IPFS Kubo
│       ├── deepfake_service.py    ← Dummy detector
│       ├── review_service.py      ← Simpan keputusan reviewer
│       ├── metadata_service.py    ← Build metadata ringkas
│       └── solana_service.py      ← Kirim memo ke Solana devnet
├── database/
│   └── schema.sql                 ← DDL PostgreSQL (CREATE TABLE IF NOT EXISTS)
├── storage/
│   ├── uploaded/                  ← File video yang diupload
│   └── tmp/
├── docs/
│   ├── architecture.md
│   └── api-flow.md
├── scripts/
│   ├── test_ipfs.ps1
│   ├── test_postgres.ps1
│   └── test_solana.ps1
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Requirement

### Software

| Software | Versi | Keterangan |
|----------|-------|-----------|
| Docker Desktop | ≥ 4.x | Wajib |
| Docker Compose | ≥ 2.x | Termasuk dalam Docker Desktop |
| Solana CLI | ≥ 1.18 | Untuk membuat wallet devnet |
| PowerShell | ≥ 7.x | Untuk testing (opsional) |

### Port yang digunakan

| Service | Port |
|---------|------|
| FastAPI | 8000 |
| PostgreSQL | 5432 |
| IPFS API | 5001 |
| IPFS Gateway | 8080 |
| IPFS Swarm | 4001 |

---

## Konfigurasi .env

Salin `.env.example` ke `.env` lalu sesuaikan nilainya:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/macOS
cp .env.example .env
```

Isi `.env`:

```env
# ── App ───────────────────────────────────────────────────────
APP_ENV=lab
APP_DEBUG=true

# ── PostgreSQL ────────────────────────────────────────────────
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=deepfake_lab
POSTGRES_USER=deepfake_user
POSTGRES_PASSWORD=deepfake_password
DATABASE_URL=postgresql://deepfake_user:deepfake_password@postgres:5432/deepfake_lab

# ── IPFS ──────────────────────────────────────────────────────
IPFS_API_URL=http://ipfs:5001
IPFS_GATEWAY_URL=http://localhost:8080/ipfs

# ── Storage ───────────────────────────────────────────────────
STORAGE_UPLOAD_DIR=storage/uploaded

# ── Solana ────────────────────────────────────────────────────
SOLANA_RPC_URL=https://api.devnet.solana.com
SOLANA_CLUSTER=devnet
SOLANA_EXPLORER_BASE_URL=https://explorer.solana.com/tx

# Pilih salah satu:
SOLANA_KEYPAIR_PATH=/app/config/devnet-keypair.json   # ← direkomendasikan
SOLANA_PRIVATE_KEY=                                    # ← alternatif (base58)

# ── Review ────────────────────────────────────────────────────
REVIEWER_TOKEN=change-this-lab-token
```

> **Catatan keamanan:**
> - Jangan commit file `.env` ke git (sudah ada di `.gitignore`)
> - Jangan gunakan private key wallet yang berisi SOL mainnet
> - `REVIEWER_TOKEN` di lab ini tidak divalidasi secara strict — gunakan autentikasi proper di production

---

## Menjalankan dengan Docker Compose

### Langkah pertama

```powershell
# Masuk ke folder project
cd deepfake-lab

# Buat file .env
Copy-Item .env.example .env
# Edit .env — minimal isi SOLANA_KEYPAIR_PATH atau SOLANA_PRIVATE_KEY

# Build dan jalankan semua container
docker compose up -d --build

# Cek status container
docker ps
```

Container yang harus aktif:

```
NAMES                    STATUS
deepfake_lab_api         Up (healthy)
deepfake_lab_postgres    Up (healthy)
deepfake_lab_ipfs        Up
```

### Cek API berjalan

```powershell
# Health check
Invoke-RestMethod http://localhost:8000/health

# Health check database
Invoke-RestMethod http://localhost:8000/health/db

# Buka Swagger UI di browser
Start-Process "http://localhost:8000/docs"
```

### Perintah operasional

```powershell
# Lihat log API
docker logs deepfake_lab_api -f

# Lihat log PostgreSQL
docker logs deepfake_lab_postgres

# Restart service API saja
docker compose restart api

# Stop semua container (data tetap tersimpan)
docker compose down

# Stop dan hapus semua data (reset total)
docker compose down -v
```

---

## Membuat Tabel Database

### Otomatis saat pertama kali

Schema SQL dijalankan otomatis oleh PostgreSQL saat container pertama kali dibuat, dari file `database/schema.sql`.

### Manual jika perlu reset

```powershell
# Jalankan schema SQL ke dalam container PostgreSQL
docker exec -i deepfake_lab_postgres psql `
  -U deepfake_user -d deepfake_lab `
  < database/schema.sql

# Verifikasi tabel berhasil dibuat
docker exec deepfake_lab_postgres psql `
  -U deepfake_user -d deepfake_lab `
  -c "\dt"
```

Output yang diharapkan:

```
              List of relations
 Schema |        Name         | Type  |    Owner
--------+---------------------+-------+-------------
 public | blockchain_records  | table | deepfake_user
 public | detection_results   | table | deepfake_user
 public | reviews             | table | deepfake_user
 public | videos              | table | deepfake_user
```

### Cek index

```powershell
docker exec deepfake_lab_postgres psql `
  -U deepfake_user -d deepfake_lab `
  -c "\di idx_*"
```

---

## Panduan Pipeline Lengkap

### Setup Wallet Solana Devnet (sekali saja)

```bash
# 1. Install Solana CLI
# Windows: download dari https://github.com/anza-xyz/agave/releases
# Linux/macOS:
sh -c "$(curl -sSfL https://release.anza.xyz/stable/install)"

# 2. Set ke devnet
solana config set --url https://api.devnet.solana.com

# 3. Buat keypair baru
solana-keygen new --outfile ~/.config/solana/deepfake-lab.json
# Simpan seed phrase yang muncul!

# 4. Lihat public key
solana-keygen pubkey ~/.config/solana/deepfake-lab.json

# 5. Airdrop 2 SOL (gratis di devnet)
solana airdrop 2 ~/.config/solana/deepfake-lab.json

# 6. Cek saldo
solana balance ~/.config/solana/deepfake-lab.json
# Output: 2 SOL
```

Tambahkan ke `docker-compose.yml` agar file keypair bisa diakses container:

```yaml
services:
  api:
    volumes:
      - ./app:/app/app
      - ./storage:/app/storage
      - ~/.config/solana/deepfake-lab.json:/app/config/devnet-keypair.json:ro  # tambahkan ini
```

Lalu di `.env`:

```env
SOLANA_KEYPAIR_PATH=/app/config/devnet-keypair.json
```

---

### 1. Upload Video

**Swagger UI:** `POST /videos/upload` → pilih file → Execute

**PowerShell:**

```powershell
$response = Invoke-RestMethod `
  -Uri "http://localhost:8000/videos/upload" `
  -Method POST `
  -Form @{ file = Get-Item ".\contoh-video.mp4" }

$response | ConvertTo-Json
```

**curl:**

```bash
curl -X POST http://localhost:8000/videos/upload \
  -F "file=@contoh-video.mp4"
```

**Contoh response:**

```json
{
  "video_id": "047bd47f-5c16-4090-9a20-87ab23531646",
  "original_filename": "contoh-video.mp4",
  "sha256": "a3f1c2d4e5b60718293a...",
  "ipfs_cid": "QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco",
  "ipfs_gateway_url": "http://localhost:8080/ipfs/QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco",
  "status": "uploaded",
  "message": "Video berhasil diupload, dikirim ke IPFS, dan metadata disimpan ke PostgreSQL."
}
```

Simpan nilai `video_id` dan `ipfs_cid` untuk langkah berikutnya.

---

### 2. Jalankan Deteksi

**Swagger UI:** `POST /videos/{video_id}/detect` → masukkan `video_id` → Execute

**PowerShell:**

```powershell
$videoId = "047bd47f-5c16-4090-9a20-87ab23531646"

$detect = Invoke-RestMethod `
  -Uri "http://localhost:8000/videos/$videoId/detect" `
  -Method POST

$detect | ConvertTo-Json
```

**Contoh response:**

```json
{
  "video_id": "047bd47f-5c16-4090-9a20-87ab23531646",
  "label": "fake",
  "confidence": 0.8741,
  "method": "dummy_detector_v1",
  "explanation": "Dummy detector mendeteksi indikasi manipulasi pada frame video. Ini adalah prediksi awal untuk kebutuhan pipeline lab, bukan analisis visual nyata.",
  "status": "detected"
}
```

> **Catatan:** Label (`fake`/`real`) dan confidence dihasilkan secara acak setiap kali endpoint dipanggil. Ini adalah dummy detector — bukan analisis AI nyata.

---

### 3. Reviewer Memberi Keputusan

**Nilai `reviewer_decision` yang valid:**

| Nilai | Arti |
|-------|------|
| `confirmed_fake` | Reviewer mengonfirmasi video adalah deepfake |
| `confirmed_real` | Reviewer mengonfirmasi video adalah asli |
| `uncertain` | Reviewer tidak dapat menentukan |
| `rejected` | Video ditolak (tidak relevan, kualitas buruk, dll) |

**Swagger UI:** `POST /reviews/{video_id}/decision` → masukkan `video_id` dan request body → Execute

**PowerShell:**

```powershell
$videoId = "047bd47f-5c16-4090-9a20-87ab23531646"

$body = @{
  reviewer_decision = "confirmed_fake"
  reviewer_note     = "Gerakan wajah tidak natural pada menit 0:23-0:31"
} | ConvertTo-Json

$review = Invoke-RestMethod `
  -Uri "http://localhost:8000/reviews/$videoId/decision" `
  -Method POST `
  -Body $body `
  -ContentType "application/json"

$review | ConvertTo-Json
```

**Contoh response:**

```json
{
  "video_id": "047bd47f-5c16-4090-9a20-87ab23531646",
  "reviewer_decision": "confirmed_fake",
  "reviewer_note": "Gerakan wajah tidak natural pada menit 0:23-0:31",
  "status": "reviewed",
  "message": "Keputusan reviewer berhasil disimpan"
}
```

---

### 4. Submit Metadata ke Solana Devnet

> **Prasyarat:** Wallet devnet harus memiliki SOL. Jalankan `solana airdrop 2` jika saldo 0.

**Swagger UI:** `POST /blockchain/{video_id}/submit` → masukkan `video_id` → Execute

**PowerShell:**

```powershell
$videoId = "047bd47f-5c16-4090-9a20-87ab23531646"

$submit = Invoke-RestMethod `
  -Uri "http://localhost:8000/blockchain/$videoId/submit" `
  -Method POST

$submit | ConvertTo-Json
```

**Contoh response:**

```json
{
  "video_id": "047bd47f-5c16-4090-9a20-87ab23531646",
  "status": "submitted",
  "tx_signature": "5jG8kZnPqRs3AbCdEfGhIjKlMnOpQrStUvWxYz1234567890",
  "explorer_url": "https://explorer.solana.com/tx/5jG8kZnPqRs3AbCdEfGhIjKlMnOpQrStUvWxYz1234567890?cluster=devnet",
  "fee_lamports": 5000,
  "fee_sol": "0.000005000",
  "memo_size_bytes": 247,
  "message": "Metadata berhasil dikirim ke Solana devnet."
}
```

Buka `explorer_url` di browser untuk melihat transaksi di Solana Explorer.

---

### 5. Public Verification

**Browser langsung:**

```
http://localhost:8000/public/verify/QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco
```

**Swagger UI:** `GET /public/verify/{cid}` → masukkan CID → Execute

**Verifikasi berdasarkan SHA-256:**

```
http://localhost:8000/public/verify/hash/a3f1c2d4e5b60718293a...
```

**PowerShell:**

```powershell
$cid = "QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco"

$result = Invoke-RestMethod `
  -Uri "http://localhost:8000/public/verify/$cid"

$result | ConvertTo-Json -Depth 5
```

**Contoh response sukses:**

```json
{
  "cid": "QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco",
  "sha256": "a3f1c2d4e5b60718293a4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a",
  "video_status": "blockchain_submitted",
  "detection": {
    "label": "fake",
    "confidence": 0.8741,
    "method": "dummy_detector_v1"
  },
  "review": {
    "decision": "confirmed_fake",
    "note": "Gerakan wajah tidak natural pada menit 0:23-0:31"
  },
  "blockchain": {
    "transaction_signature": "5jG8kZnPqRs3AbCdEfGhIjKlMnOpQrStUvWxYz1234567890",
    "explorer_url": "https://explorer.solana.com/tx/5jG8kZnPqRs3AbCdEfGhIjKlMnOpQrStUvWxYz1234567890?cluster=devnet"
  },
  "verified_at": "2026-05-31T10:23:45.123456",
  "lab_notice": "This verification result is generated by a lab proof-of-concept system."
}
```

---

## Pipeline Lengkap Satu Script

Script PowerShell ini menjalankan seluruh pipeline dari upload hingga verifikasi publik:

```powershell
# ============================================================
# pipeline.ps1 — Pipeline lengkap Deepfake Verification Lab
# ============================================================

$BASE_URL = "http://localhost:8000"
$VIDEO_FILE = ".\contoh-video.mp4"   # ganti dengan path video Anda

# ── Step 1: Upload ───────────────────────────────────────────
Write-Host "`n[1/5] Upload video..." -ForegroundColor Cyan

$upload = Invoke-RestMethod `
  -Uri "$BASE_URL/videos/upload" `
  -Method POST `
  -Form @{ file = Get-Item $VIDEO_FILE }

$videoId = $upload.video_id
$cid     = $upload.ipfs_cid

Write-Host "    video_id : $videoId"
Write-Host "    cid      : $cid"
Write-Host "    sha256   : $($upload.sha256_hash)"

# ── Step 2: Detect ───────────────────────────────────────────
Write-Host "`n[2/5] Menjalankan deteksi..." -ForegroundColor Cyan

$detect = Invoke-RestMethod `
  -Uri "$BASE_URL/videos/$videoId/detect" `
  -Method POST

Write-Host "    label      : $($detect.label)"
Write-Host "    confidence : $($detect.confidence)"

# ── Step 3: Review ───────────────────────────────────────────
Write-Host "`n[3/5] Submit keputusan reviewer..." -ForegroundColor Cyan

$reviewBody = @{
  reviewer_decision = "confirmed_fake"
  reviewer_note     = "Gerakan wajah tidak natural — test pipeline lab"
} | ConvertTo-Json

$review = Invoke-RestMethod `
  -Uri "$BASE_URL/reviews/$videoId/decision" `
  -Method POST `
  -Body $reviewBody `
  -ContentType "application/json"

Write-Host "    decision : $($review.reviewer_decision)"
Write-Host "    status   : $($review.status)"

# ── Step 4: Submit ke Solana ─────────────────────────────────
Write-Host "`n[4/5] Submit metadata ke Solana devnet..." -ForegroundColor Cyan

$submit = Invoke-RestMethod `
  -Uri "$BASE_URL/blockchain/$videoId/submit" `
  -Method POST

Write-Host "    tx_signature : $($submit.tx_signature)"
Write-Host "    explorer_url : $($submit.explorer_url)"
Write-Host "    fee_lamports : $($submit.fee_lamports)"

# ── Step 5: Public Verification ──────────────────────────────
Write-Host "`n[5/5] Public verification..." -ForegroundColor Cyan

$verify = Invoke-RestMethod `
  -Uri "$BASE_URL/public/verify/$cid"

Write-Host "    video_status     : $($verify.video_status)"
Write-Host "    detection.label  : $($verify.detection.label)"
Write-Host "    review.decision  : $($verify.review.decision)"
Write-Host "    tx_signature     : $($verify.blockchain.transaction_signature)"
Write-Host "    lab_notice       : $($verify.lab_notice)"

Write-Host "`n✅ Pipeline selesai!" -ForegroundColor Green
Write-Host "   Explorer: $($verify.blockchain.explorer_url)"
```

---

## Contoh Response API

### Upload berhasil

```json
{
  "video_id": "uuid",
  "original_filename": "video.mp4",
  "sha256": "a3f1c2...",
  "ipfs_cid": "QmXoy...",
  "ipfs_gateway_url": "http://localhost:8080/ipfs/QmXoy...",
  "status": "uploaded",
  "message": "Video berhasil diupload..."
}
```

### Deteksi selesai

```json
{
  "video_id": "uuid",
  "label": "fake",
  "confidence": 0.8741,
  "method": "dummy_detector_v1",
  "explanation": "Dummy detector mendeteksi...",
  "status": "detected"
}
```

### Review tersimpan

```json
{
  "video_id": "uuid",
  "reviewer_decision": "confirmed_fake",
  "reviewer_note": "...",
  "status": "reviewed",
  "message": "Keputusan reviewer berhasil disimpan"
}
```

### Blockchain submitted

```json
{
  "video_id": "uuid",
  "status": "submitted",
  "tx_signature": "5jG8kZ...",
  "explorer_url": "https://explorer.solana.com/tx/5jG8kZ...?cluster=devnet",
  "fee_lamports": 5000,
  "fee_sol": "0.000005000",
  "memo_size_bytes": 247,
  "message": "Metadata berhasil dikirim ke Solana devnet."
}
```

---

## Troubleshooting

### Container tidak mau start

```powershell
# Lihat error detail
docker compose logs

# Rebuild dari awal
docker compose down
docker compose up -d --build --force-recreate
```

### API tidak bisa konek ke PostgreSQL

```
detail: "could not connect to server: Connection refused"
```

```powershell
# Cek apakah postgres container berjalan
docker ps | Select-String postgres

# Cek log postgres
docker logs deepfake_lab_postgres

# Cek koneksi dari dalam container api
docker exec deepfake_lab_api python -c "
import psycopg2
conn = psycopg2.connect('postgresql://deepfake_user:deepfake_password@postgres:5432/deepfake_lab')
print('OK')
"
```

### Upload gagal — IPFS tidak bisa diakses

```
502: Upload ke IPFS gagal: Tidak bisa konek ke IPFS API di http://ipfs:5001
```

```powershell
# Cek IPFS container
docker ps | Select-String ipfs
docker logs deepfake_lab_ipfs

# Test IPFS API dari dalam container
docker exec deepfake_lab_api curl -s http://ipfs:5001/api/v0/version
```

### Submit Solana gagal — wallet tidak dikonfigurasi

```
400: Wallet Solana belum dikonfigurasi.
     Isi SOLANA_KEYPAIR_PATH atau SOLANA_PRIVATE_KEY di .env
```

Pastikan `.env` sudah diisi dan file keypair di-mount ke container:

```yaml
# docker-compose.yml
volumes:
  - ~/.config/solana/deepfake-lab.json:/app/config/devnet-keypair.json:ro
```

```env
# .env
SOLANA_KEYPAIR_PATH=/app/config/devnet-keypair.json
```

### Submit Solana gagal — saldo 0

```
400: Saldo wallet devnet 0 lamports. Jalankan airdrop terlebih dahulu.
```

```bash
solana airdrop 2 ~/.config/solana/deepfake-lab.json

# Jika rate-limited, gunakan faucet web:
# https://faucet.solana.com
```

### Submit Solana gagal — timeout

```
400: Timeout menunggu konfirmasi transaksi Solana devnet.
```

Devnet kadang lambat. Coba lagi beberapa menit kemudian. Cek status devnet di:
`https://status.solana.com`

### Video belum bisa disubmit ke Solana

```
400: Video belum dapat disubmit (status saat ini: 'detected')
```

Pastikan urutan pipeline benar:
1. `POST /videos/{id}/detect` → status `detected`
2. `POST /reviews/{id}/decision` → status `reviewed`
3. `POST /blockchain/{id}/submit` → status `blockchain_submitted`

### Tabel tidak ditemukan

```
psycopg2.errors.UndefinedTable: relation "videos" does not exist
```

```powershell
# Jalankan ulang schema SQL
docker exec -i deepfake_lab_postgres psql `
  -U deepfake_user -d deepfake_lab `
  < database/schema.sql
```

### Port sudah dipakai

```
Error: bind: address already in use 0.0.0.0:5432
```

```powershell
# Cari proses yang menggunakan port
netstat -ano | findstr :5432

# Atau ganti port di docker-compose.yml
# "5433:5432" → akses di localhost:5433
```

---

## Batasan Versi Lab

Ini adalah proof-of-concept dengan batasan yang disengaja:

| Aspek | Batasan |
|-------|---------|
| **Detektor** | Dummy detector — hasil random, bukan analisis AI nyata |
| **Autentikasi** | Tidak ada autentikasi reviewer — siapapun bisa submit review |
| **Upload** | Tidak ada validasi tipe/ukuran file yang ketat |
| **Blockchain** | Hanya Solana devnet — bukan mainnet |
| **Skalabilitas** | Single instance — tidak untuk concurrent load tinggi |
| **Storage** | File lokal — bukan distributed storage production |
| **IPFS** | Single node Kubo — bukan IPFS production cluster |
| **Secret** | Private key disimpan di env/file — bukan HSM/KMS |
| **Testing** | Tidak ada unit test atau integration test otomatis |
| **Monitoring** | Tidak ada observability, alerting, atau logging production |

---

## Roadmap Pengembangan

Berikut fitur yang dibutuhkan jika project ini dilanjutkan ke tahap lebih serius:

### Infrastruktur
- [ ] HTTPS dengan SSL termination (Nginx/Traefik)
- [ ] Container health check yang proper
- [ ] Environment separation (dev/staging/prod)
- [ ] Secrets management (HashiCorp Vault / AWS Secrets Manager)

### Deteksi
- [ ] Integrasi model deepfake detection nyata (FaceForensics++, DeepFace, dll)
- [ ] GPU acceleration untuk inferensi
- [ ] Batch processing untuk banyak video
- [ ] Model versioning

### Autentikasi & Otorisasi
- [ ] Reviewer authentication (JWT / OAuth2)
- [ ] Role-based access control (reviewer, admin, viewer)
- [ ] Audit trail reviewer action

### Blockchain
- [ ] Migrasi ke Solana mainnet-beta setelah testing selesai
- [ ] Anchor Program untuk logika verifikasi on-chain
- [ ] Multi-signature reviewer (threshold approval)
- [ ] NFT sertifikat verifikasi

### API & Developer Experience
- [ ] API versioning (`/v1/`, `/v2/`)
- [ ] Rate limiting
- [ ] Webhook notifications
- [ ] SDK client (Python, JavaScript)

### Observability
- [ ] Structured logging (JSON) ke ELK / Loki
- [ ] Metrics dengan Prometheus + Grafana
- [ ] Distributed tracing (OpenTelemetry)
- [ ] Error alerting (Sentry)

---

## Lisensi

Project ini dibuat untuk keperluan laboratorium dan riset.
Tidak direkomendasikan untuk penggunaan production tanpa modifikasi signifikan.

---

*Dibuat sebagai proof-of-concept untuk membuktikan arsitektur verifikasi video deepfake berbasis IPFS + Solana devnet.*
