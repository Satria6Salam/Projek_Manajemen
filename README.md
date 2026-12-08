# STRUKKU — Panduan Menjalankan Program

Aplikasi pencatat keuangan dari struk belanja: **foto struk → OCR → kategori otomatis (ML) → koreksi → simpan → dashboard bulanan**.

```text
strukku/
├── backend/        Server API (Python FastAPI + OCR RapidOCR/Tesseract + model TF-IDF/Naive Bayes)
├── mobile/         Aplikasi Android (Flutter)
└── README.md       Panduan ini
```

Urutan menjalankan selalu: **1) nyalakan backend → 2) jalankan aplikasi Flutter**.

---

## 0. Persiapan (sekali saja)

| Kebutuhan | Cek dengan | Catatan |
|---|---|---|
| Python 3.11 – 3.13 (64-bit) | `python --version` | Centang *Add Python to PATH* saat instalasi |
| Tesseract OCR + bahasa Indonesia | `& "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs` | Harus memuat `eng` dan `ind`. Installer: https://github.com/UB-Mannheim/tesseract/wiki |
| Flutter SDK + Android SDK | `flutter doctor` | Android Studio dengan plugin Flutter & Dart |
| Emulator Android atau HP Android | `flutter devices` | API 24+ |
| *(opsional)* Ollama + model `qwen3-vl:2b-instruct` | `ollama list` | Hanya bila ingin mencoba model AI lokal, lihat [bagian 4](#model-ai-lokal-opsional). |

RapidOCR (OCR utama di server) terpasang otomatis lewat `pip install -r requirements.txt`;
Tesseract tetap dibutuhkan sebagai pembaca kedua.

---

## 1. Menjalankan backend

Buka PowerShell:

```powershell
cd D:\strukku\backend

# a. Buat virtual environment (sekali saja)
python -m venv .venv
.venv\Scripts\Activate.ps1
#   Jika ditolak: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# b. Instal dependensi (sekali saja)
python -m pip install --upgrade pip
pip install -r requirements.txt

# c. Jalankan server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Setelah langkah a–b pernah dilakukan, cukup **dobel klik `backend\jalankan_server.bat`** untuk menyalakan server.

> **Pertama kali:** klik kanan `jalankan_server.bat` → **Run as administrator** satu kali.
> File ini membuat aturan Windows Firewall "STRUKKU API" (TCP 8000) dan "STRUKKU Discovery"
> (UDP 8765) supaya HP bisa menemukan dan menghubungi laptop. Setelah itu cukup dobel klik biasa.

**Siapkan file `.env`** (sekali saja). File ini berisi kunci rahasia, jadi tidak ikut dibagikan.
Salin `backend\.env.example` menjadi `backend\.env`, lalu isi `JWT_SECRET_KEY` dengan hasil perintah
`python -c "import secrets; print(secrets.token_urlsafe(48))"`. Pengaturan untuk pengembangan lokal:
- Database SQLite (`backend\strukku.db`, dibuat otomatis saat server pertama kali start bila belum ada).
- `REQUIRE_EMAIL_VERIFICATION=false` → akun baru langsung bisa login tanpa email.
- Foto struk disimpan di `backend\storage\uploads\`.

Untuk memakai Supabase, ganti `DATABASE_URL` di `.env` (contoh ada di dalam file), lalu restart server.

**Cek server berjalan** — buka di browser laptop:
- http://127.0.0.1:8000/api/v1/health → `"status": "ok"`
- http://127.0.0.1:8000/docs → dokumentasi Swagger untuk mencoba API

Biarkan jendela server tetap terbuka selama aplikasi dipakai.

---

## 2. Menjalankan aplikasi Flutter

Buka terminal **baru** (server tetap berjalan di terminal pertama):

```powershell
cd D:\strukku\mobile
flutter pub get
```

Lalu pilih sesuai perangkat:

| Perangkat | Perintah | Alamat server yang dipakai |
|---|---|---|
| Emulator Android | `flutter run` | otomatis `http://10.0.2.2:8000` |
| HP Android fisik (Wi-Fi sama dengan laptop) | `flutter run` | **dicari otomatis**, tidak perlu mengetik IP |
| Mode demo tanpa backend | `flutter run --dart-define=USE_FASTAPI=false` | data disimpan di HP, akun demo `satria@gmail.com` / `Strukku123` |

**Koneksi HP ↔ laptop otomatis.** HP dan laptop cukup berada di Wi-Fi/hotspot yang sama.
Saat aplikasi dibuka, atau saat server tiba-tiba tidak bisa dihubungi (mis. laptop pindah Wi-Fi
sehingga IP-nya berubah), aplikasi mencari server sendiri:
1. mengirim siaran UDP `STRUKKU_DISCOVER` ke port 8765, dan server menjawab alamatnya;
2. bila siaran diblokir router, aplikasi memindai jaringan `/24` di port 8000 dan memastikan
   yang menjawab memang server STRUKKU (`/api/v1/health`);
3. alamat yang ditemukan disimpan di HP, lalu permintaan yang gagal diulang otomatis.

Alamat juga bisa dicek atau diisi manual: **Profil → Sumber data → Koneksi server**, atau tombol
**Koneksi server** di halaman Login, lalu pilih **Cari otomatis** atau **Simpan manual**.

> `--dart-define=API_BASE_URL=...` masih bisa dipakai, tetapi alamat itu **dikunci** dan
> pencarian otomatis dimatikan. Jangan memakainya kalau laptop sering ganti Wi-Fi.

Atau lewat Android Studio: **File → Open → `D:\strukku\mobile`**, pilih emulator, tekan **Run**.

> Proyek Flutter ini hanya berisi platform **Android**. Untuk Windows/Web jalankan dulu
> `flutter create . --platforms=windows,web` di folder `mobile`.

### Membuat file APK

```powershell
cd D:\strukku\mobile
flutter build apk --release
```

Hasil: `mobile\build\app\outputs\flutter-apk\app-release.apk`. Tanpa `API_BASE_URL`, APK
mencari server sendiri di jaringan yang sama (lihat di atas).

---

## 3. Mencoba alur lengkap

1. Di aplikasi: **Daftar** akun baru → login.
2. Tekan tombol kamera di Beranda → foto struk (atau pilih dari galeri).
3. Periksa hasil di layar **Koreksi & Validasi** — item bertanda kuning perlu diperiksa kategorinya.
4. **Simpan** → total pengeluaran dan distribusi kategori di Beranda bertambah.

Di emulator, cara termudah memasukkan foto struk: seret file gambar ke jendela emulator, lalu pilih dari galeri.

---

## 4. Fitur pindai buram, klasifikasi, dan rekomendasi

**Alur pindai (mode server, default)**
1. Saat memotret, kamera menunggu HP diam (sensor gerak) supaya foto tidak goyang. Bila foto
   terlalu buram/gelap, aplikasi **mewajibkan foto ulang**; bila tanggal/total tidak terbaca,
   aplikasi menawarkan foto ulang.
2. Foto dikirim ke server (`POST /api/v1/scans`) bersama teks hasil ML Kit di HP, lalu dibaca
   oleh beberapa OCR sekaligus (lihat "Cara struk dibaca" di bawah). Hasilnya: toko, alamat,
   tanggal, barang (jumlah & harga satuan), total, dan kategori per barang.
3. Di layar validasi, jumlah barang bisa diubah dengan tombol −/+ (harga total ikut dihitung
   bila harga satuan diketahui). Kolom dan kata yang diragukan diberi tanda supaya dicek.
   Catatan dari server (mutu foto, total tidak cocok) ditampilkan.
4. Saat disimpan, `scan_id` ikut dikirim sehingga **foto struk tersimpan di server** dan bisa
   dibuka lagi dari detail struk (ketuk foto untuk memperbesar).
5. Bila server tidak terjangkau atau tidak bisa membaca struk, aplikasi otomatis memakai
   OCR di HP (ML Kit) seperti di bawah.

**Cara struk dibaca (3 OCR saling memeriksa)**

| OCR | Tempat | Peran |
|---|---|---|
| ML Kit (Google) | HP | Pembaca pertama; teksnya ikut dikirim ke server sebagai pembanding. |
| RapidOCR (model PaddleOCR, ONNX) | Server | Pembaca utama, paling kuat untuk angka dan kolom harga. |
| Tesseract | Server | Pembaca ketiga / penengah bila hasil lain berbeda atau janggal. |

Setiap hasil OCR disusun menjadi data struk. Yang dipakai adalah hasil yang **angkanya paling
konsisten** (jumlah harga barang = subtotal/total). Nama barang diambil per kata dari pembaca yang
ejaannya paling benar, dan server belajar dari koreksi pengguna per toko. Pengaturan di
`backend\.env`: `OCR_ENGINE=auto` (RapidOCR + Tesseract) dan `OCR_TESSERACT=always`
(`on_demand` = Tesseract hanya dipanggil bila perlu, `off` = mati).

Uji integrasi aplikasi ↔ server (backend harus sedang berjalan):
```powershell
cd D:\strukku\mobile
flutter test test/server_scan_integration_test.dart --dart-define=RUN_SERVER_TESTS=true --dart-define=API_BASE_URL=http://127.0.0.1:8000 --dart-define=TEST_RECEIPT_IMAGE=C:/path/foto_struk.jpg
```

**Foto buram / gelap / pudar**
- Di aplikasi (OCR ML Kit di HP, dipakai saat offline / mode demo): bila hasil baca belum lengkap, foto otomatis
  diperjelas (cahaya diratakan, tulisan dipertajam, kontras ditarik) lalu dibaca ulang;
  bila masih kurang, dicoba penajaman lebih kuat. Hasil terbaik dipilih otomatis dan
  layar validasi menampilkan catatan mutu foto (mis. "foto buram").
- Di server (`POST /api/v1/scans`, RapidOCR + Tesseract): pembacaan bertingkat yang sama, ditambah
  peringatan mutu foto pada respons.

**Klasifikasi barang** — urutan penentu kategori (`CLASSIFIER_PIPELINE` di `backend\.env`):
`user_history → keyword_rules → id_model → ml_model`
- Teks OCR diperbaiki dulu: angka/huruf tertukar (`TE1UR` → telur), kata terpecah
  (`FRESHMI LK` → fresh milk), kata tergabung, salah eja ringan.
- `id_model`: TF-IDF + Naive Bayes nama barang berbahasa Indonesia (±10.000 contoh,
  data dari smart_receipt_v2 + kata kunci), dilatih otomatis saat server start.
- Data latih: `backend\app\data\training_items_id.json`; kata kunci: `keyword_rules.json`.

Mengukur akurasi (dari folder `backend`, venv aktif):
```powershell
python -m scripts.evaluate_classifier --csv tests/data/classification_eval_ocr.csv --show-errors
python -m scripts.evaluate_ocr path\ke\foto_struk.jpg
```

**Analisis, anggaran, dan notifikasi** (setara smart_receipt_v2):
- **Analisis & tren** (Beranda → "Lihat lengkap", atau Profil → Analisis & tren): pilih periode
  **Hari / Bulan / Tahun**, grafik pengeluaran harian, persona, temuan, pengeluaran per kategori
  beserta saran, **toko favorit**, **tren bulanan** (12 bulan) dan **tren tahunan**, termasuk
  "bulan terboros", "naik/turun 3 bulan berturut-turut", dan perbandingan dengan tahun lalu.
- **Anggaran bulanan** (Profil → Anggaran bulanan): batas total dan per kategori, bilah pemakaian,
  dan peringatan di Beranda saat pemakaian ≥ 80% atau melewati batas. Batas disimpan di HP per akun.
- **Notifikasi** (Profil → Notifikasi): pengingat harian (jam bisa diubah), ringkasan mingguan
  (Minggu 19.00), dan peringatan anggaran 80% / 100%. Android 13+ akan meminta izin notifikasi
  saat aplikasi pertama dibuka; di HP Xiaomi, izinkan juga *Autostart* agar pengingat tetap muncul.
- Endpoint backend baru: `GET /api/v1/analytics/period?date_from=&date_to=` dan `GET /api/v1/analytics/yearly`.

**Fitur tambahan**
- **Model belajar dari koreksi**: setiap koreksi kategori menjadi data latih `id_model`; server
  melatih ulang otomatis di latar belakang (beberapa detik). Matikan dengan
  `LEARN_FROM_CORRECTIONS=false` di `backend\.env`.
- **Kinerja model** (Profil → Kinerja model): akurasi kategori otomatis menurut koreksi Anda,
  per kategori, per sumber prediksi, tren per bulan, dan barang yang paling sering dikoreksi
  (`GET /api/v1/analytics/model`). Hanya di mode server.
- **Catat manual tanpa struk** (tombol ✎ di samping tombol kamera di Beranda): untuk parkir, ojek,
  warung, dll. Kategori ditebak otomatis setelah nama barang diketik.
- **Deteksi struk ganda**: bila tanggal, total, dan nama toko sama dengan struk yang sudah ada,
  aplikasi bertanya "Simpan tetap?" (server: kode `POSSIBLE_DUPLICATE`, kirim `allow_duplicate=true`).
- **Ekspor laporan Excel (.xlsx)** (Fitur → Ekspor, pilih bulan; atau ikon bagikan di halaman Analisis):
  satu baris per barang + ringkasan kategori; bisa dibuka di Excel / Google Sheets dan dibagikan
  lewat WhatsApp, email, atau Drive.

- **Cari & filter riwayat** (Beranda → Struk terbaru → Lihat semua): cari nama toko/barang,
  filter kategori dan rentang tanggal, lengkap dengan jumlah & total hasil filter.
- **Riwayat harga** (Profil → Riwayat harga, atau ketuk barang di detail struk): harga satuan
  barang di setiap toko, toko termurah, dan selisih hematnya (`GET /api/v1/items/price-history?q=`).
- **Pindai banyak struk** dari galeri: pilih beberapa foto sekaligus, setiap struk diproses dan
  divalidasi bergantian ("Struk 2 dari 5"); yang tidak terbaca dilewati.
- **Pengeluaran berulang** (Profil → Pengeluaran berulang): langganan/tagihan bulanan dengan
  tanggal jatuh tempo; dicatat otomatis saat aplikasi dibuka, bisa dijeda atau dihapus.

- **Lokasi toko** (Profil → Lokasi toko, atau alamat di detail struk): alamat toko dibaca dari
  struk (hingga 3 baris, nomor telepon dibuang, salah baca seperti `J1.` → `Jl.` diperbaiki; bisa
  disunting di layar validasi). Setelah struk disimpan, server mencari **titik koordinat toko**
  di latar belakang dengan OpenStreetMap (Nominatim, gratis, tanpa API key), memakai urutan:
  1. **GPS HP saat struk difoto**, bila foto diambil ≤ 6 jam dari waktu transaksi, akurasi ≤ 150 m,
     dan dekat (≤ 2,5 km) dengan alamat di struk;
  2. **cabang terdekat** dengan nama toko yang sama (≤ 1 km);
  3. **alamat di struk** yang dicari di peta.

  Struk tanpa alamat dilengkapi alamat dari titik GPS. Toko lalu dibuka di Google Maps tepat di
  titik koordinatnya. Hasil pencarian disimpan (tabel `geocode_cache`) supaya tidak dicari ulang.
  Izin lokasi diminta sekali saat memotret; bila ditolak, lokasi dicari dari alamat saja.
  Yang dikirim ke Nominatim hanya nama/alamat toko dan titik GPS, bukan data akun.
  Matikan dengan `GEOCODER=off` di `backend\.env`. Backend: kolom `merchant_address`,
  `merchant_lat`, `merchant_lon`, `location_source` (migrasi otomatis) dan `GET /api/v1/stores`.
- **Tampilan baru**: header Beranda dan kartu total memakai foto Unsplash (lihat
  `mobile/assets/images/CREDITS.md`); kartu kategori, struk, temuan, anggaran, dan toko memakai
  motif ikon kategori yang digambar kode.

### Model AI lokal (opsional)

Selain OCR, server bisa memakai model AI pembaca gambar yang berjalan di komputer sendiri
(Qwen3-VL lewat Ollama; gratis, foto tidak dikirim ke luar). Hasil model **tidak langsung
dipercaya**: setiap harga harus benar-benar tercetak menurut OCR dan jumlahnya harus cocok dengan
total. Bila tidak, server tetap memakai hasil OCR, dan total yang berbeda ditandai untuk dicek.

**Bawaannya mati** (`VISION_EXTRACTION=off`), karena di laptop tanpa GPU NVIDIA satu struk butuh
±3,5 menit (OCR saja ±10 detik). Nyalakan hanya di komputer ber-GPU:

```powershell
winget install Ollama.Ollama
ollama pull qwen3-vl:2b-instruct     # ±1,9 GB; pakai varian -instruct, bukan qwen3-vl:2b
```
Lalu di `backend\.env`: `VISION_EXTRACTION=local`, restart server, cek
http://127.0.0.1:8000/api/v1/health bagian `vision`. Lokasi penyimpanan model bisa dipindah dengan
variabel lingkungan Windows `OLLAMA_MODELS` (mis. `D:\ollama\models`).

Hasil uji pada 40 foto struk nyata (4 kondisi foto):

| | OCR saja | OCR + model lokal |
|---|---|---|
| Total benar | 85% | 82% |
| Barang benar (F1) | 83% | 89% |
| Waktu per struk (CPU, tanpa GPU) | ±11 detik | ±203 detik |

**Rekomendasi** (seperti smart_receipt_v2), dihitung di aplikasi:
- **Beranda → Analisis & Rekomendasi**: tipe pengeluaran (persona), rata-rata per hari,
  proyeksi akhir bulan, perbandingan dengan bulan lalu, kategori dominan, hari paling boros,
  toko langganan, dan saran hemat.
- **Kategori**: saran untuk setiap kategori yang ada pengeluarannya.
- **Koreksi & Validasi**: saran berdasarkan kategori terbesar di struk yang baru dipindai.

---

## 5. Menjalankan pengujian

```powershell
# Backend
cd D:\strukku\backend
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q

# Flutter
cd D:\strukku\mobile
flutter analyze
flutter test
```

**Benchmark akurasi pembacaan struk** (dari folder `backend`, venv aktif). Script ini membuat
struk sintetis berbagai format dan memakai 10 foto struk nyata (`tests/data/receipts/real`), lalu
merusaknya dengan 12 kondisi foto (buram, goyang, gelap, pudar, miring, resolusi rendah, dll.):

```powershell
$env:PYTHONPATH = "."
python scripts/receipt_benchmark.py                       # semua (±264 gambar)
python scripts/receipt_benchmark.py --only real           # hanya 10 struk nyata x 12 kondisi
python scripts/receipt_benchmark.py --conditions clean,motion --workers 1
```

Hasil terakhir pada struk nyata (120 gambar, OCR saja): toko 90%, tanggal 97%, total 94%,
barang (F1) 92%, salah tanpa ditandai 3%, ±10 detik per struk. Titik terlemah: foto goyang
(*motion*), karena itu aplikasi meminta foto ulang bila foto terlalu buram.
Uji pengaturan lain dengan variabel lingkungan, mis. `$env:OCR_TESSERACT="off"` atau
`$env:VISION_EXTRACTION="local"`.

---

## 6. Masalah umum

| Gejala | Penyebab & solusi |
|---|---|
| Aplikasi: *"Tidak dapat terhubung ke server"* | Backend belum jalan; server tidak memakai `--host 0.0.0.0`; HP dan laptop beda Wi-Fi; atau aturan firewall belum dibuat (jalankan `jalankan_server.bat` sebagai administrator sekali). Lalu buka **Koneksi server → Cari otomatis**. |
| Pencarian otomatis tidak menemukan server | Beberapa Wi-Fi kampus/kantor memisahkan perangkat (*client isolation*). Pakai hotspot HP, atau isi IP laptop (`ipconfig` → *IPv4 Address*) lewat **Koneksi server → Simpan manual**. |
| Lokasi toko tidak muncul di peta | Server butuh internet untuk Nominatim; alamat struk terlalu umum; izin lokasi HP ditolak; atau `GEOCODER=off`. Alamat bisa disunting di detail struk, lalu lokasi dicari ulang. |
| `JWT_SECRET_KEY harus memiliki minimal 48 karakter` | `.env` hilang/rusak. Salin `.env.example` → `.env`, isi kunci dari `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `/health` menunjukkan OCR tidak siap | Tesseract belum terinstal atau `TESSERACT_CMD` di `.env` salah lokasi; pastikan bahasa `ind` ada. Bila RapidOCR tidak siap: `pip install -r requirements.txt` ulang. |
| `/health` bagian `vision` tidak siap | Hanya bila `VISION_EXTRACTION=local`: Ollama belum jalan atau model belum diunduh (`ollama list`). |
| *"Email belum diverifikasi"* saat login | Pastikan `REQUIRE_EMAIL_VERIFICATION=false` di `backend\.env`, restart server. |
| `pip install` gagal dengan *Read timed out* | Koneksi lambat. Ulangi dengan `pip install --default-timeout=120 --retries 10 -r requirements.txt`. |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` lalu ulangi. |
| Build Flutter error setelah ganti versi/kode | `flutter clean` lalu `flutter pub get`. |
| Teks struk tidak terbaca | Foto lebih terang, struk lurus dan memenuhi layar; atau pilih **Isi Manual**. |

Dokumentasi lebih rinci:
- Backend: `backend\README.md`, kontrak API untuk Flutter: `backend\docs\API_FRONTEND.md`
- Flutter: `mobile\README.md`, `mobile\CARA_MENJALANKAN.md`
