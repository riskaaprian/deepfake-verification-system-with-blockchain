# Deepfake Verification System - Lab Version

Project ini adalah proof-of-concept sederhana untuk sistem verifikasi video deepfake.

Tujuan utama bukan production, tetapi membuktikan alur berikut:

```text
Upload video
→ simpan ke IPFS
→ hitung SHA-256
→ deteksi deepfake dummy/model sederhana
→ reviewer memberi keputusan
→ metadata dikirim ke Solana devnet
→ publik cek hasil berdasarkan CID atau hash

Perintah Menjalankan Project di Windows PowerShell
Masuk ke folder project
cd deepfake-lab
Buat file .env
Copy-Item .env.example .env
Jalankan Docker Compose
docker compose up -d --build
Cek container aktif
docker ps

Seharusnya muncul container:

deepfake_lab_api
deepfake_lab_postgres
deepfake_lab_ipfs
Cek log API
docker logs deepfake_lab_api
Cek Swagger UI

Buka browser:

http://localhost:8000/docs
Cek health endpoint
curl http://localhost:8000/health

Atau di PowerShell:

Invoke-RestMethod http://localhost:8000/health

Output yang diharapkan:

{
  "status": "ok",
  "service": "deepfake-lab-api"
}
Stop project
docker compose down
Stop dan hapus volume database/IPFS

Gunakan ini hanya jika ingin reset total:

docker compose down -v

----------------------------------------
