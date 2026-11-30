# STRUKKU

Aplikasi Flutter untuk otomatisasi pencatatan transaksi keuangan dari struk belanja:
**pindai struk -> OCR -> parsing -> klasifikasi kategori -> koreksi pengguna -> simpan -> dashboard**.

Desain mengikuti dokumen *Progres Task 2.0* (flowchart, ERD, mockup Figma).
Secara default aplikasi memakai **backend FastAPI** (`backend/`): struk dibaca server dengan
RapidOCR + Tesseract dan teks ML Kit dari HP, lalu kategorinya ditentukan model di server.
**Mode demo tanpa backend** tetap ada (`--dart-define=USE_FASTAPI=false`, lihat bagian 5).

Panduan menjalankan seluruh sistem (backend + aplikasi): [`../README.md`](../README.md).

## 1. Persyaratan

- Flutter SDK stabil terbaru (Dart >= 3.4; Flutter >= 3.22) dan Android SDK.
- Android Studio dengan plugin **Flutter** dan **Dart**.
- Android Emulator (API 24+) atau HP Android.

## 2. Membuka dan menyiapkan proyek

1. Ekstrak `STRUKKU_Flutter_Android_Studio.zip`.
2. Android Studio -> **File > Open** -> pilih folder `STRUKKU`.
3. **Langkah satu kali** — buat file build Gradle Android. Folder `android/` di ZIP berisi manifest (izin kamera),
   `MainActivity`, dan resource, tetapi file Gradle (`build.gradle.kts`, `settings.gradle.kts`, Gradle wrapper)
   dibuat oleh Flutter agar cocok dengan versi Flutter Anda. Di terminal (Terminal di Android Studio), dari folder `STRUKKU`:

   ```bash
   flutter create . --project-name strukku --org com.strukku --platforms=android
   ```

   Perintah ini hanya menambah file yang belum ada dan tidak menimpa file yang sudah ada.
   Setelah selesai, pastikan `android/app/src/main/AndroidManifest.xml` masih memuat izin `CAMERA`
   (cadangannya ada di `docs/AndroidManifest.main.backup.xml`).
4. Ambil dependency:

   ```bash
   flutter pub get
   ```

Jika Gradle meminta `minSdk` lebih tinggi, ubah `minSdk` di `android/app/build.gradle(.kts)`
(paket `camera` dan ML Kit membutuhkan minimal 21).

## 3. Menjalankan di emulator

1. Buat emulator di **Device Manager** (mis. Pixel 6, API 34).
2. Untuk menguji kamera: **Advanced Settings > Camera > Back camera = `VirtualScene` atau `Webcam0`**.
3. Pilih emulator di toolbar, lalu **Run** (atau `flutter run`).

Masuk dengan **akun demo** (tombol "Mode demo: isi akun demo" di halaman Login):

| Email | Password |
|---|---|
| `satria@gmail.com` | `Strukku123` |

Akun demo berisi 24 struk Oktober 2026 (total Rp1.250.000) yang cocok dengan mockup Figma.
Akun yang Anda daftarkan sendiri mulai dari kosong.

## 4. Menguji kamera dan galeri

- **Kamera:** tekan tombol kamera di Beranda, izinkan akses kamera, arahkan ke struk, tekan shutter, lalu **Gunakan Foto**.
  Pada emulator dengan `VirtualScene`, teks struk tidak akan terbaca; gunakan galeri atau `Webcam0` yang diarahkan ke struk.
- **Anti-goyang:** sensor gerak (`sensors_plus`) memantau HP sebelum memotret (`steadiness_tracker.dart`).
  Foto yang terlalu buram atau gelap **wajib diulang**; bila tanggal/total tidak terbaca, aplikasi menawarkan foto ulang.
- **Izin lokasi:** saat memotret dengan kamera, aplikasi meminta izin lokasi sekali dan mengambil
  posisi HP tanpa menahan proses scan (`capture_location.dart`, paket `geolocator`). Posisi itu
  dipakai server untuk menemukan titik toko. Foto dari galeri tidak membawa lokasi. Bila izin
  ditolak atau GPS mati, scan tetap berjalan dan lokasi dicari dari alamat di struk.
- **Galeri:** tekan ikon galeri di halaman Pindai. Untuk memasukkan foto struk ke emulator, seret file gambar
  ke jendela emulator (masuk ke galeri), lalu pilih.
- Jika OCR tidak menemukan teks struk, muncul dialog dengan pilihan **Ulangi**, **Isi Manual**, atau **Pakai Contoh Demo**.
- Jika izin kamera ditolak atau kamera tidak ada, ditampilkan pesan dan tombol **Pilih dari Galeri**.

## 5. Mode demo tanpa backend

Aktif dengan `flutter run --dart-define=USE_FASTAPI=false`:

- Login/registrasi lokal (password disimpan sebagai hash + salt di SQLite).
- Struk tersimpan di **SQLite** di perangkat (struktur sama dengan PostgreSQL).
- OCR memakai Google ML Kit di perangkat (butuh gambar yang jelas).
- Klasifikasi kategori adalah **simulasi berbasis kata kunci** dan ditandai "Mode demo" di layar validasi.
  Ini **bukan** model TF-IDF + Naive Bayes; model asli berada di backend Python.
- Data demo: `lib/data/local/demo_data.dart`.

## 6. Terhubung ke backend FastAPI (default)

- Saklar: `lib/core/constants/app_config.dart` -> `useFastApi` (default `true`), atau `--dart-define=USE_FASTAPI=...`.
- Kontrak endpoint: `../backend/docs/API_FRONTEND.md` (rancangan lama: `docs/API_CONTRACT_DRAFT.md`).

**Alamat server ditemukan otomatis**, jadi IP laptop tidak perlu diketik atau diubah saat ganti Wi-Fi.
Urutan alamat yang dipakai (`lib/data/remote/api_config.dart`):

1. `--dart-define=API_BASE_URL=...` bila diisi saat build. Alamat ini **dikunci** dan pencarian otomatis mati.
2. Alamat terakhir yang berhasil atau diisi manual (disimpan di `SharedPreferences`).
3. Bawaan platform: emulator Android `http://10.0.2.2:8000`, Windows/Web `http://127.0.0.1:8000`.

Bila alamat tidak bisa dihubungi, `ServerLocator` (`lib/data/remote/server_locator.dart`) mencari server:
siaran UDP `STRUKKU_DISCOVER` ke port 8765, lalu bila tidak ada jawaban, pemindaian jaringan `/24`
di port 8000 yang dicek lewat `/api/v1/health`. `FastApiClient` lalu mengulang permintaan yang gagal
satu kali dengan alamat baru. Pencarian juga berjalan saat aplikasi dibuka.

Cek atau ubah alamat dari aplikasi: **Profil → Sumber data → Koneksi server** (atau tombol
**Koneksi server** di halaman Login), lalu pilih **Cari otomatis** atau **Simpan manual**. Isian manual
boleh berupa IP saja (`192.168.1.5`); `http://` dan `:8000` ditambahkan otomatis.

Syarat di laptop: server dijalankan dengan `--host 0.0.0.0` (`backend\jalankan_server.bat`), dan aturan
firewall dibuat sekali (jalankan `.bat` itu sebagai administrator). Di Wi-Fi yang memisahkan perangkat
(*client isolation*), pakai hotspot HP atau isi IP manual.

**Lokasi toko.** Saat struk disimpan, aplikasi mengirim `device_lat`, `device_lon`, `device_accuracy`.
Server mencari koordinat toko di latar belakang, lalu halaman **Lokasi toko** dan detail struk membuka
Google Maps tepat di titik `merchant_lat,merchant_lon` (`maps_launcher.dart`). Bila koordinat belum ada,
Maps dibuka dengan pencarian alamat.

## 7. Database PostgreSQL

```bash
createdb strukku
psql -d strukku -f database/schema_postgresql.sql
psql -d strukku -f database/seed_categories.sql
```

Detail: `database/README_DATABASE.md`.

## 8. Pengujian

```bash
flutter analyze
flutter test
flutter build apk --debug
```

Test mencakup parsing struk (berbagai format, tanggal salah baca, alamat multi-baris), format/validator,
hash password, model & JSON, data demo (24 struk, Rp1.250.000, total per kategori), penilaian foto
goyang/buram, normalisasi alamat server (`ApiConfig.normalize`), dan widget Login/Register.
Hasil terakhir: **92 tes lulus**.

## 9. Package utama

| Package | Fungsi |
|---|---|
| `camera` | Pratinjau kamera, shutter, flash |
| `image_picker` | Memilih gambar dari galeri |
| `google_mlkit_text_recognition` | OCR on-device (teksnya juga dikirim ke server sebagai pembanding) |
| `image` | Memperjelas foto buram/gelap sebelum dibaca ulang |
| `sensors_plus` | Mendeteksi HP goyang sebelum memotret |
| `geolocator` | Posisi HP saat memotret (untuk lokasi toko) |
| `sqflite`, `path`, `path_provider` | SQLite lokal dan penyimpanan foto |
| `shared_preferences` | Sesi login dan alamat server terakhir |
| `crypto` | Hash password SHA-256 + salt |
| `http` | Klien FastAPI dan pencarian server otomatis |
| `url_launcher` | Membuka lokasi toko di Google Maps |
| `flutter_local_notifications`, `timezone`, `flutter_timezone` | Pengingat dan peringatan anggaran |
| `excel`, `share_plus` | Ekspor laporan `.xlsx` dan membagikannya |

Struktur folder: `docs/PROJECT_STRUCTURE.md`.

## 10. Batasan yang disengaja

- Ambang confidence (`lowConfidenceThreshold = 0.70`) adalah pilihan implementasi, bukan ketentuan dokumen.
- Batas anggaran per kategori disimpan di HP per akun (tidak ada di ERD, jadi tidak disinkronkan ke server).
- Halaman Profil sengaja sederhana (dokumen tidak memberi mockup-nya).
- Font: memakai font bawaan Material, bukan font Figma.
 