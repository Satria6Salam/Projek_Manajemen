# STRUKKU Backend API v2

Backend aplikasi STRUKKU: **login/registrasi**, **pindai struk (OCR)**, **prediksi kategori barang** (riwayat koreksi pengguna → aturan kata kunci → model TF-IDF + Multinomial Naive Bayes), **pencatatan transaksi**, serta **dashboard & analitik bulanan**.

Dokumen ini adalah panduan menjalankan. Kontrak endpoint lengkap untuk tim Flutter ada di [`docs/API_FRONTEND.md`](docs/API_FRONTEND.md).

---

## Daftar isi

1. [Yang berubah dari versi sebelumnya](#1-yang-berubah-dari-versi-sebelumnya)
2. [Struktur folder & arsitektur](#2-struktur-folder--arsitektur)
3. [Persiapan (sekali saja)](#3-persiapan-sekali-saja)
4. [Instalasi & menjalankan server](#4-instalasi--menjalankan-server)
5. [Mengatur `.env` (SQLite atau Supabase)](#5-mengatur-env-sqlite-atau-supabase)
6. [Mencoba API lewat Swagger](#6-mencoba-api-lewat-swagger)
7. [Menghubungkan ke aplikasi Flutter](#7-menghubungkan-ke-aplikasi-flutter)
8. [Menjalankan pengujian otomatis](#8-menjalankan-pengujian-otomatis)
9. [Cara menambah / mengubah fitur](#9-cara-menambah--mengubah-fitur)
10. [Deploy ke server (Docker)](#10-deploy-ke-server-docker)
11. [Troubleshooting](#11-troubleshooting)
12. [Keamanan kredensial](#12-keamanan-kredensial)

---

## 1. Yang berubah dari versi sebelumnya

| Masalah di versi lama | Perbaikan di v2 |
|---|---|
| Tidak ada login; `user_id` dikirim bebas oleh klien | Register/Login dengan JWT; semua data struk terikat ke pengguna yang login, pengguna lain tidak bisa mengakses |
| Tidak ada data untuk Beranda & halaman Kategori | `GET /dashboard`, `GET /analytics/categories`, `GET /analytics/monthly` |
| Struk tidak bisa diubah/dihapus, tanpa filter/paginasi | `PUT`, `PATCH item`, `DELETE`, filter bulan/kategori/pencarian + paginasi |
| Foto disimpan tapi tidak pernah bisa dilihat lagi | Foto dikompres, metadata GPS dibuang, bisa dibuka lewat endpoint ber-token |
| Model ML tidak mengenal kata Indonesia (*susu, sabun, teh, obat* → semua "Makanan" ±40%) | Rangkaian penentu kategori: **riwayat koreksi pengguna → kata kunci Indonesia → model ML**; barang ber-keyakinan rendah ditandai `needs_review` |
| Koreksi pengguna tidak mengubah apa pun | Koreksi diingat: barang yang sama di scan berikutnya otomatis memakai kategori koreksi; data koreksi bisa diekspor untuk melatih ulang model |
| Parser sederhana: baris "HARGA JUAL"/kembalian bisa terbaca sebagai barang, qty tidak terbaca | Parser baru: qty & harga satuan, nama dan harga di 2 baris, tanggal teks ("03 Nov 2026"), jam, berhenti di baris total |
| Foto HP miring tidak diluruskan | Rotasi EXIF diperbaiki, gambar kecil diperbesar sebelum OCR |
| `create_all` tidak bisa mengubah tabel yang sudah ada | Migrasi database dengan **Alembic** (otomatis saat start); database lama di-upgrade tanpa kehilangan data |
| Kategori disinkronkan dengan `commit` di setiap request `GET` | Sinkron sekali saat server start, dari file katalog JSON |
| OCR memblokir server (fungsi sinkron di endpoint async) | Endpoint berat berjalan di thread pool |
| Format error tidak seragam | Semua error: `{"detail": "...", "code": "KODE"}` |
| Password database Supabase tertulis di `.env` dalam zip | `.env` tidak disertakan; lihat [bagian 12](#12-keamanan-kredensial) |
| Hanya Tesseract; foto HP struk thermal sering salah baca | **3 OCR saling memeriksa**: RapidOCR (utama) + Tesseract di server + teks ML Kit dari HP; dipilih bacaan yang angkanya konsisten, nama barang digabung per kata ([bagian 2](#cara-struk-dibaca)) |
| HP harus diisi IP laptop dan diubah setiap ganti Wi-Fi | Server menjawab siaran **UDP 8765**; aplikasi menemukan server sendiri ([bagian 7](#7-menghubungkan-ke-aplikasi-flutter)) |
| Alamat toko hanya teks | Titik koordinat toko dicari otomatis (GPS saat memotret + OpenStreetMap Nominatim) ([bagian 5](#lokasi-toko-geocoder)) |

---

## 2. Struktur folder & arsitektur

```text
strukku_backend/
├── app/
│   ├── main.py                  # membuat aplikasi FastAPI + proses startup
│   ├── core/                    # config (.env), keamanan (JWT/bcrypt), error, utilitas waktu
│   ├── db/                      # koneksi database & runner migrasi
│   ├── models/                  # tabel SQLAlchemy: users, categories, receipts, receipt_items
│   ├── schemas/                 # bentuk request/response (Pydantic) = kontrak dengan Flutter
│   ├── services/                # LOGIKA BISNIS (auth, scan, receipt, dashboard, kategori)
│   ├── api/
│   │   ├── deps.py              # dependency: db, user login, OCR, classifier, storage
│   │   ├── router.py            # daftar semua router
│   │   └── v1/                  # endpoint HTTP (tipis, hanya memanggil services)
│   ├── integrations/            # KOMPONEN YANG BISA DIGANTI
│   │   ├── ocr/                 #   base.py (kontrak), rapid.py (RapidOCR), tesseract.py, enhance.py
│   │   ├── parser/              #   base.py + regex_parser.py
│   │   ├── classifier/          #   user_history, keyword_rules, id_model, sklearn_model, chain
│   │   ├── vision/              #   local_extractor.py (Qwen3-VL/Ollama), claude_extractor.py — opsional
│   │   ├── geo/                 #   nominatim.py (alamat ↔ koordinat, OpenStreetMap)
│   │   ├── storage/             #   base.py + local.py
│   │   └── providers.py         #   memilih implementasi berdasarkan .env
│   └── data/
│       ├── category_catalog.json   # nama tampilan, ikon, warna kategori
│       ├── keyword_rules.json      # kata kunci & singkatan barang Indonesia
│       └── id_regions.txt          # provinsi & kota (pengenal baris alamat)
├── alembic/versions/            # riwayat perubahan skema database
├── models/model_tfidf_mnb_v1.joblib
├── scripts/                     # export_training_data.py, receipt_benchmark.py, evaluate_*.py
├── tests/                       # pengujian otomatis (pytest)
├── docs/API_FRONTEND.md         # kontrak API untuk tim Flutter
├── docs/openapi.json            # spesifikasi OpenAPI (bisa diimpor ke Postman)
├── .env.example
├── requirements.txt / requirements-dev.txt
└── Dockerfile
```

Alur satu request selalu sama: **route (`api/v1`) → service (`services/`) → model/integrasi**. Route tidak berisi logika, service tidak tahu soal HTTP, dan integrasi (OCR, model, penyimpanan) hanya dipakai lewat kontraknya. Karena itu satu bagian bisa diganti tanpa mengubah bagian lain.

Alur pindai struk:

```text
Foto (+ teks ML Kit dari HP) ─► POST /scans ─► validasi gambar ─► OCR (RapidOCR + Tesseract) ─► parser
      ─► pilih bacaan paling konsisten ─► penentu kategori ─► JSON hasil scan
                                              │
                     riwayat koreksi pengguna ──► kata kunci ──► model ML
Pengguna memeriksa & mengoreksi ─► POST /receipts (dengan scan_id, GPS saat memotret)
      ─► tersimpan ─► (latar belakang) cari koordinat toko ─► muncul di dashboard & Lokasi toko
```

### Cara struk dibaca

Logika ada di `app/services/receipt_reader.py`:

1. **Beberapa bacaan.** RapidOCR (model PaddleOCR lewat ONNX) membaca foto asli dan versi yang
   diperjelas. Tesseract ikut membaca bila `OCR_TESSERACT=always`, atau hanya bila perlu
   (`on_demand`: bacaan belum konsisten, pembaca berbeda pendapat, tanggal/total hilang). Teks ML
   Kit dari HP (`device_text`) ikut menjadi kandidat.
2. **Pilih yang paling konsisten.** Setiap bacaan diurai parser. Bacaan yang jumlah harga
   barangnya sama dengan subtotal/total, dengan nama paling terbaca, yang dipakai.
3. **Gabungkan nama barang.** Untuk barang yang sama (harga sama), nama diambil dari pembaca yang
   ejaannya paling benar, lalu kata yang masih rusak diganti per kata ("voting kata").
   Nama yang terpotong dilengkapi dari pembaca lain.
4. **Tandai yang ragu.** Kolom yang tidak konsisten dan kata yang diragukan dikirim di respons
   supaya aplikasi menyorotnya di layar validasi.
5. **(Opsional) model AI lokal.** Bila `VISION_EXTRACTION=local`, model Qwen3-VL membaca foto
   bersamaan dengan OCR. Hasilnya dipakai **hanya** bila jumlahnya cocok, totalnya masuk akal
   (bukan angka "Bayar"), dan ≥ 85% harganya tercetak di teks OCR. Bila tidak, model hanya mengisi
   kolom kosong (mis. alamat). Total yang berbeda antara model dan OCR ditandai untuk dicek.

---

## 3. Persiapan (sekali saja)

### A. Python
Gunakan **Python 3.11, 3.12, atau 3.13 (64-bit)**. Saat instalasi di Windows, centang **Add Python to PATH**.

```powershell
python --version
```

### B. Tesseract OCR
**Windows**
1. Unduh installer dari https://github.com/UB-Mannheim/tesseract/wiki dan instal.
2. Saat instalasi, di bagian *Additional language data*, centang **Indonesian**.
3. Lokasi default: `C:\Program Files\Tesseract-OCR\tesseract.exe`.
4. Jika lupa mencentang Indonesian: unduh `ind.traineddata` dari https://github.com/tesseract-ocr/tessdata dan taruh di `C:\Program Files\Tesseract-OCR\tessdata\`.

**macOS**: `brew install tesseract tesseract-lang`
**Ubuntu/Debian**: `sudo apt install tesseract-ocr tesseract-ocr-ind`

Cek (buka terminal baru setelah instalasi):
```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs
```
Daftar harus memuat `eng` dan `ind`.

### C. RapidOCR
Tidak perlu instalasi terpisah: paket `rapidocr-onnxruntime` ikut terpasang dari
`requirements.txt` dan modelnya sudah ada di dalam paket.

### D. (Opsional) Model AI lokal — Ollama
Hanya untuk `VISION_EXTRACTION=local`. Tanpa GPU satu struk butuh ±3,5 menit, jadi sebaiknya
dipakai di komputer dengan GPU NVIDIA.
```powershell
winget install Ollama.Ollama
ollama pull qwen3-vl:2b-instruct     # ±1,9 GB
```
Pakai varian **`-instruct`**. Varian `qwen3-vl:2b` adalah model "berpikir" yang menulis ribuan
token penalaran dulu, sehingga struk tidak selesai dibaca. Untuk menyimpan model di drive lain,
set variabel lingkungan Windows `OLLAMA_MODELS` (mis. `D:\ollama\models`) lalu jalankan ulang Ollama.
Server lain yang punya API kompatibel OpenAI (mis. `llama-server` dari llama.cpp) juga bisa
dipakai lewat `LOCAL_VISION_URL`.

---

## 4. Instalasi & menjalankan server

Semua perintah dijalankan dari folder `strukku_backend`.

```powershell
cd path\ke\strukku_backend

# 1. Buat & aktifkan virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1
#   macOS/Linux: source .venv/bin/activate
#   Jika PowerShell menolak: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 2. Instal dependensi
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Buat file konfigurasi
Copy-Item .env.example .env
#   macOS/Linux: cp .env.example .env
#   Buka .env, ganti JWT_SECRET_KEY (lihat bagian 5)

# 4. Jalankan server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Saat start, server otomatis: membuat/meng-upgrade tabel database, memuat model ML, dan menyinkronkan 6 kategori. Log terakhir yang muncul: `STRUKKU siap. Dokumentasi API: /docs`.

Buka di browser:
- Dokumentasi interaktif (Swagger): http://127.0.0.1:8000/docs
- Status sistem: http://127.0.0.1:8000/api/v1/health → semua bagian harus `"ready": true` dan `"status": "ok"`.

> `--host 0.0.0.0` diperlukan agar HP di jaringan Wi-Fi yang sama bisa mengakses server. Untuk akses dari laptop sendiri saja, boleh dihapus.

Di Windows, cara termudah adalah **dobel klik `jalankan_server.bat`**: mengaktifkan venv, menampilkan
IP laptop, lalu menjalankan server dengan `--host 0.0.0.0`. **Pertama kali, jalankan sebagai
administrator** (klik kanan → *Run as administrator*) supaya dibuat aturan firewall "STRUKKU API"
(TCP 8000) dan "STRUKKU Discovery" (UDP 8765).

---

## 5. Mengatur `.env` (SQLite atau Supabase)

### Database
**SQLite untuk pengujian/development lokal** — tidak perlu instalasi apa pun:
```env
DATABASE_URL=sqlite:///./strukku.db
```

**Supabase PostgreSQL**:
```env
DATABASE_URL=postgresql+psycopg://postgres.PROJECT_REF:PASSWORD_BARU@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require
```
Untuk `APP_ENV=production`, SQLite ditolak saat konfigurasi dimuat dan backend tidak akan
start. Gunakan PostgreSQL/Supabase untuk produksi. Jangan memasang SQLite sebagai volume
container atau menjadikannya penyimpanan database produksi.
Ambil URL dari Supabase Dashboard → *Project Settings* → *Database* → *Connection string* (mode *Session pooler*). Jika password mengandung karakter khusus (`@ : / # ?`), tulis dalam bentuk URL-encoded (mis. `@` → `%40`).

Database Supabase yang sudah berisi tabel dari backend versi lama **tidak perlu dihapus**: saat server start, backend mendeteksi skema lama, menandainya sebagai revisi awal, lalu menambah kolom baru. Data lama tetap ada; kategori lama (F&B, Transportasi, dll.) dinonaktifkan, tidak dihapus.

### Kunci JWT (wajib diganti)
Buat string acak:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Tempel hasilnya ke `JWT_SECRET_KEY=` di `.env`. Jika kunci diganti, semua pengguna harus login ulang.

### Pengaturan lain yang sering diubah
| Variabel | Fungsi |
|---|---|
| `OCR_ENGINE` | `auto` (default) = RapidOCR + Tesseract; `tesseract` = Tesseract saja. |
| `OCR_TESSERACT` | `always` (default), `on_demand` (dipanggil hanya bila bacaan lain belum yakin), atau `off`. Hasil benchmark ketiganya mirip; `always` paling sedikit salah tanpa ditandai. |
| `TESSERACT_CMD` | Lokasi `tesseract.exe`. Kosongkan di macOS/Linux. |
| `LOW_CONFIDENCE_THRESHOLD` | Di bawah nilai ini (default `0.7` = 70%) barang ditandai "Periksa". |
| `CLASSIFIER_PIPELINE` | Urutan penentu kategori. Mis. `ml_model` saja untuk menguji model murni. |
| `OCR_PSM` | Mode segmentasi Tesseract. `4` (default) cocok untuk struk; coba `6` bila hasil kurang baik. |
| `LAN_DISCOVERY` | Server menjawab pencarian otomatis dari HP. Kosong = aktif di development, mati di production. `DISCOVERY_PORT` (8765) dan `HTTP_PORT` (8000) bisa diubah. |
| `GEOCODER` | `nominatim` (default) mencari koordinat toko; `off` mematikannya. Lihat di bawah. |
| `VISION_EXTRACTION` | `off` (default), `local` (model AI lokal, dicek silang dengan OCR), atau `claude` (Claude API, foto dikirim ke Anthropic, butuh `ANTHROPIC_API_KEY`). |
| `LOCAL_VISION_URL`, `LOCAL_VISION_MODEL` | Alamat server model lokal (default Ollama `http://127.0.0.1:11434/v1`) dan namanya (`qwen3-vl:2b-instruct`). |
| `CORS_ORIGINS` | Untuk Flutter Web di produksi, isi domain web (pisahkan dengan koma). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Lama sesi login (default 7 hari). |

Setelah mengubah `.env`, restart server (Ctrl+C lalu jalankan ulang).

### Lokasi toko (`GEOCODER`)

Setelah `POST /receipts` atau perubahan nama/alamat toko, server mencari koordinat toko di latar
belakang (`app/services/location_service.py`) dengan urutan:

1. **GPS HP saat memotret** (`device_lat`, `device_lon`, `device_accuracy` dikirim aplikasi), bila
   foto diambil ≤ 6 jam dari transaksi, akurasi ≤ 150 m, dan ≤ 2,5 km dari alamat di struk;
2. **cabang terdekat** dengan nama toko sama, ≤ 1 km dari titik acuan;
3. **alamat di struk** yang dicari di OpenStreetMap Nominatim.

Hasil disimpan di `receipts.merchant_lat`, `merchant_lon`, dan `location_source` (`gps`,
`nama_toko`, atau `alamat`). Struk tanpa alamat dilengkapi dari titik GPS (*reverse geocoding*).
Pencarian disimpan di tabel `geocode_cache`, dan permintaan ke Nominatim dibatasi ±1 per detik
sesuai aturan layanannya. Yang dikirim hanya nama/alamat toko dan titik GPS, dengan User-Agent
umum (`GEOCODER_USER_AGENT`). Server perlu internet untuk fitur ini; tanpa internet struk tetap
tersimpan, hanya koordinatnya kosong.

---

## 6. Mencoba API lewat Swagger

1. Buka http://127.0.0.1:8000/docs.
2. **`POST /api/v1/auth/register`** → *Try it out* → isi:
   ```json
   {"full_name": "Reza", "email": "reza@gmail.com", "password": "rahasia123"}
   ```
3. Klik tombol **Authorize** (gembok, kanan atas) → isi *username* = email, *password* → **Authorize**. Sekarang semua endpoint bergembok bisa dicoba.
4. **`POST /api/v1/scans`** → pilih foto struk → *Execute*. Perhatikan `items[].category`, `confidence_percent`, `needs_review`, dan `scan_id`.
5. **`POST /api/v1/receipts`** → kirim data hasil scan (sertakan `scan_id`). Contoh lengkap ada di `docs/API_FRONTEND.md`.
6. **`GET /api/v1/dashboard`** → ringkasan bulan ini untuk Beranda.

Untuk Postman: *Import* → pilih `docs/openapi.json`.

---

## 7. Menghubungkan ke aplikasi Flutter

**Base URL** (server dijalankan dengan `--host 0.0.0.0`):
| Perangkat | Base URL |
|---|---|
| Emulator Android | `http://10.0.2.2:8000/api/v1` |
| Simulator iOS / Flutter Web / Desktop | `http://127.0.0.1:8000/api/v1` |
| HP fisik (Wi-Fi yang sama) | **ditemukan otomatis** (lihat di bawah); manual: `http://<IP-laptop>:8000/api/v1` |

**Penemuan server otomatis.** Saat start, server membuka port **UDP 8765**
(`app/services/discovery_service.py`). Aplikasi mengirim siaran `STRUKKU_DISCOVER`, dan server
membalas JSON berisi alamat dan port HTTP-nya. Bila siaran diblokir router, aplikasi memindai
jaringan `/24` di port 8000 dan memeriksa `/api/v1/health` (nama layanan harus berisi `STRUKKU`).
Alamat yang ditemukan disimpan di HP. Setiap kali server tidak bisa dihubungi (mis. laptop pindah
Wi-Fi), aplikasi mencari ulang dan mengulang permintaannya, jadi IP tidak perlu diubah manual.

Catatan untuk HP fisik/emulator Android:
- Buat aturan firewall sekali dengan `jalankan_server.bat` sebagai administrator (TCP 8000 + UDP 8765),
  atau izinkan Python di pop-up Windows Firewall.
- Wi-Fi yang memisahkan perangkat (*client isolation*, sering di kampus/kantor) memblokir pencarian;
  pakai hotspot HP atau isi IP manual di aplikasi (**Koneksi server → Simpan manual**).
- `android:usesCleartextTraffic="true"` sudah ada di `AndroidManifest.xml`, jadi `http://` di jaringan lokal diizinkan.

Setiap request selain register/login/categories/health wajib memakai header:
```
Authorization: Bearer <access_token>
```
Gambar struk juga butuh header tersebut:
```dart
Image.network('$host${receipt.imageUrl}', headers: {'Authorization': 'Bearer $token'})
```
Ringkasan endpoint per layar, contoh request/response, dan daftar kode error: **`docs/API_FRONTEND.md`**.

---

## 8. Menjalankan pengujian otomatis

```powershell
pip install -r requirements-dev.txt
pytest -q
```
Pengujian memakai database sementara dan OCR tiruan, jadi tidak menyentuh data asli dan tidak butuh Tesseract. Pencarian lokasi (`GEOCODER=off`) dan penemuan server (`LAN_DISCOVERY=false`) dimatikan selama tes, dan model AI lokal diganti tiruan. Jalankan setiap kali selesai mengubah kode.

Tes lambat yang membaca foto struk nyata dengan OCR asli (butuh RapidOCR + Tesseract):
```powershell
$env:RUN_SLOW = "1"; pytest -q
```

### Benchmark akurasi pembacaan struk
`scripts/receipt_benchmark.py` membuat struk sintetis berbagai format dan memakai 10 foto struk
nyata (`tests/data/receipts/real` + `ground_truth.json`). Setiap foto dirusak dengan 12 kondisi
(buram, goyang, gelap, pudar, bayangan, miring, JPEG, resolusi rendah, dll.), lalu diukur
ketepatan toko, tanggal, total, barang (recall/presisi/F1), "salah-diam" (salah tetapi tidak
ditandai), dan waktu.

```powershell
$env:PYTHONPATH = "."
python scripts/receipt_benchmark.py                          # semua (±264 gambar)
python scripts/receipt_benchmark.py --quick                  # 6 kondisi saja
python scripts/receipt_benchmark.py --only real              # 10 struk nyata x 12 kondisi
python scripts/receipt_benchmark.py --conditions clean,motion --workers 1 --out hasil.json
```
Pengaturan `.env` bisa dibandingkan lewat variabel lingkungan, mis. `$env:OCR_TESSERACT="off"`
atau `$env:VISION_EXTRACTION="local"` (pakai `--workers 1` untuk model lokal).

Hasil terakhir:

| Pengaturan | Gambar | Total benar | Barang (F1) | Salah-diam | Detik/struk |
|---|---|---|---|---|---|
| Semua format, `OCR_TESSERACT=always` | 264 | 95% | 94% | 3% | 18,0 |
| Semua format, `on_demand` | 264 | 95% | 93% | 5% | 17,9 |
| Semua format, `off` | 264 | 93% | 93% | 5% | 15,2 |
| Struk nyata, OCR saja | 120 | 94% | 92% | 3% | 9,3 |
| Struk nyata (4 kondisi), OCR saja | 40 | 85% | 83% | 2,5% | ±11 |
| Struk nyata (4 kondisi), + model lokal (CPU) | 40 | 82% | 89% | 10%* | 203 |

\* Diukur sebelum dua perbaikan: total "Bayar" kini ditolak dan nama terpotong dilengkapi dari OCR.

---

## 9. Cara menambah / mengubah fitur

| Kebutuhan | Yang diubah |
|---|---|
| **Ganti nama/ikon/warna/deskripsi kategori** | `app/data/category_catalog.json` → restart. |
| **Tambah kategori baru** (mis. Transportasi) | Latih ulang model dengan label baru, lalu tambahkan entri dengan `key` yang sama di `category_catalog.json`. Kategori yang tidak ada di model tetap bisa dipilih manual. |
| **Barang sering salah kategori** | Tambahkan kata kunci / singkatan di `app/data/keyword_rules.json` → restart. Kata kunci terpanjang menang. |
| **Pakai model ML versi baru** | Taruh file `.joblib` di `models/`, ubah `MODEL_PATH` di `.env` → restart → cek `/api/v1/health`. Model harus Pipeline sklearn (atau dict `vectorizer` + `classifier`), dibuat dengan scikit-learn 1.6.1. |
| **Data untuk melatih ulang model** | `python -m scripts.export_training_data --corrected-only -o koreksi.csv` |
| **Tambah kolom/tabel** | 1) Ubah model di `app/models/`. 2) `alembic revision --autogenerate -m "tambah kolom x"`. 3) Periksa file baru di `alembic/versions/`. 4) Restart server (migrasi berjalan otomatis) atau `alembic upgrade head`. |
| **Tambah endpoint** | Schema di `app/schemas/`, logika di `app/services/`, route di `app/api/v1/<fitur>.py`, daftarkan di `app/api/router.py`, tambah tes di `tests/`. |
| **Ganti OCR** (mis. Google Vision) | Buat kelas turunan `OCREngine` di `app/integrations/ocr/`, daftarkan di `OCR_REGISTRY` (`providers.py`), set `OCR_ENGINE` di `.env`. Ukur dampaknya dengan `scripts/receipt_benchmark.py`. |
| **Ganti model AI lokal** (mis. `qwen3-vl:4b-instruct` di komputer ber-GPU) | `ollama pull <model>`, ubah `LOCAL_VISION_MODEL` di `.env` → restart. |
| **Ganti layanan peta** | Buat kelas dengan metode `search()` dan `reverse()` seperti `app/integrations/geo/nominatim.py`, pilih di `get_geocoder()` (`providers.py`). Untuk Nominatim milik sendiri cukup ubah `GEOCODER_URL`. |
| **Kota/provinsi di alamat tidak dikenali** | Tambahkan di `app/data/id_regions.txt` (dan `mobile/lib/core/constants/id_regions.dart`). |
| **Simpan foto di Supabase Storage/S3** | Buat kelas turunan `StorageBackend`, daftarkan di `STORAGE_REGISTRY`, set `STORAGE_BACKEND`. |
| **Format struk toko lain belum terbaca** | Tambah pola di `app/integrations/parser/regex_parser.py` dan contoh kasusnya di `tests/test_parser.py`. |
| **Perubahan yang merusak kontrak API lama** | Buat folder `app/api/v2/` dan prefix `/api/v2` agar aplikasi versi lama tetap berjalan. |

---

## 10. Deploy ke server (Docker)

```bash
docker build -t strukku-backend .
docker run -d --name strukku -p 8000:8000 --env-file .env \
  -v $(pwd)/storage:/app/storage strukku-backend
```
Image sudah berisi Tesseract + bahasa Indonesia (RapidOCR terpasang dari `requirements.txt`).
Penemuan server otomatis tidak berguna di server publik, dan otomatis mati bila `APP_ENV=production`. Untuk produksi: set `APP_ENV=production`, `JWT_SECRET_KEY` acak, `CORS_ORIGINS` spesifik, gunakan HTTPS (mis. lewat Nginx/Caddy), dan pakai PostgreSQL. Folder `storage/` harus dipasang sebagai volume agar foto tidak hilang saat container diperbarui.

---

## 11. Troubleshooting

| Gejala | Penyebab & solusi |
|---|---|
| `/health` → `ocr.ready: false` "Tesseract tidak ditemukan" | Periksa `TESSERACT_CMD` di `.env`; pastikan file `tesseract.exe` ada. Restart terminal & server. |
| `ocr.ready: false` "Data bahasa OCR belum terpasang: ind" | Pasang `ind.traineddata` (bagian 3B). |
| `ml_model.ready: false` | File model hilang atau versi scikit-learn berbeda. Jalankan `pip install -r requirements.txt` ulang. |
| `ModuleNotFoundError: No module named 'app'` | Jalankan `uvicorn` dari folder `strukku_backend`, bukan dari dalam `app/`. |
| `ZoneInfoNotFoundError: Asia/Jakarta` | `pip install tzdata`. |
| Error koneksi Supabase / `password authentication failed` | Cek URL di `.env`, password URL-encoded, pakai host *pooler* + `sslmode=require`. |
| Flutter: `Connection refused` / server tidak ditemukan otomatis | Server tidak dijalankan dengan `--host 0.0.0.0`; firewall memblokir TCP 8000/UDP 8765 (jalankan `jalankan_server.bat` sebagai administrator); HP beda Wi-Fi; Wi-Fi memakai *client isolation*; atau aplikasi di-build dengan `API_BASE_URL` lama (alamat terkunci). |
| `/health` → `vision.ready: false` | Hanya bila `VISION_EXTRACTION=local`: Ollama belum berjalan atau model belum diunduh (`ollama list`). |
| Model lokal: log "keluaran terpotong" atau sangat lambat | Memakai `qwen3-vl:2b` (varian berpikir). Ganti ke `qwen3-vl:2b-instruct`. Tanpa GPU ±3,5 menit per struk adalah wajar. |
| `location_source` tetap kosong | Server tanpa internet, alamat terlalu umum, atau `GEOCODER=off`. Struk tetap tersimpan. |
| Flutter: `401 NOT_AUTHENTICATED` | Header `Authorization: Bearer <token>` belum dikirim. `INVALID_TOKEN` = token kedaluwarsa → login ulang. |
| Scan: `OCR_EMPTY` / barang tidak terdeteksi | Foto buram/gelap/miring/terpotong. Foto struk di permukaan rata dengan cahaya cukup, isi seluruh bingkai. |
| Total struk tidak cocok (`total_matches: false`) | Ada diskon/pajak/barang yang tidak terbaca. Pengguna mengoreksi di layar validasi. |

---

## 12. Keamanan kredensial

File `.env` di zip versi sebelumnya berisi **password database Supabase asli**. Siapa pun yang menerima zip itu bisa membuka database Anda.
1. Segera **reset password database** di Supabase Dashboard → *Project Settings* → *Database* → *Reset database password*.
2. Tulis password baru hanya di `.env` lokal masing-masing anggota tim.
3. Jangan pernah memasukkan `.env` ke Git, zip tugas, chat, atau screenshot (`.env` sudah ada di `.gitignore`). Bagikan `.env.example` saja.

---

## 13. Baseline teknis dan proses pengembangan

Tahap 0 sudah menyediakan baseline project:

- Baseline pengujian dan daftar runtime: [`docs/STAGE_0_BASELINE.md`](docs/STAGE_0_BASELINE.md)
- Proses development, testing, dan deployment: [`docs/DEPLOYMENT_STAGE_0.md`](docs/DEPLOYMENT_STAGE_0.md)
- Template konfigurasi testing: [`.env.testing.example`](.env.testing.example)
- Template konfigurasi production: [`.env.production.example`](.env.production.example)
- CI pengujian otomatis: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
