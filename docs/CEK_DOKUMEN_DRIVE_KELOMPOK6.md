# Cek dokumen folder Drive KELOMPOK 6 terhadap kode terakhir

Dicek 4 Desember 2026. Acuan kode: commit `6760caf` "Penyesuaian Akhir 2" (4 Des 2026), sudah ada di GitHub.
Hanya folder KELOMPOK 6 yang dibaca; tidak ada file Drive yang diubah.

## Fakta kode terakhir yang dipakai sebagai pembanding

| Bagian | Kondisi di kode |
|---|---|
| OCR | 3 pembaca: ML Kit (HP), RapidOCR (server, utama), Tesseract (server, penengah) |
| Kategori | 7: Makanan, Minuman, Kebutuhan Rumah Tangga, Perawatan Diri, Kesehatan, **Elektronik**, Lainnya |
| Koreksi & Validasi | Jumlah −/+ dan **harga satuan bisa diketik** (total dihitung ulang) |
| Letak fitur | Tab **Fitur** (Analisis, Anggaran, Berulang, Lokasi Toko, Riwayat Harga, Ekspor, Kinerja Model, Notifikasi); Profil hanya data akun, Sumber data, Keluar |
| Kamera | Anti-goyang (sensor gerak), foto terlalu buram/gelap wajib diulang |
| Koneksi server | Dicari otomatis (UDP 8765 + pindai jaringan), menu Koneksi server |
| Lokasi toko | GPS saat memotret → cabang terdekat → alamat struk (OpenStreetMap Nominatim) |
| Basis data | 11 tabel (users, categories, receipts, receipt_items, refresh_tokens, password_reset_tokens, security_events, scan_assets, scan_feedback, ocr_corrections, geocode_cache) |
| Tes otomatis | Backend 126, Flutter 100 lulus (16 Flutter khusus dilewati) = 226 |
| Akurasi ekstraksi struk (benchmark) | Struk nyata 120 gambar: total benar 94%, barang F1 92%, salah tanpa ditandai 3%; semua format 264 gambar: total 95%, F1 94% |
| Versi aplikasi | `pubspec.yaml` masih `1.0.0+1` |

Fitur sejak 22 Nov–4 Des (tidak ada di APK 16 Nov): kamera anti-goyang dan wajib foto ulang, kategori Elektronik,
voting kata antar OCR dan sorot kata ragu, RapidOCR, koneksi server otomatis, lokasi toko via GPS, harga satuan
bisa diedit, foto latar Elektronik.

## Perlu diperbarui

| File | Yang belum sesuai | Saran |
|---|---|---|
| **StrukKu_v1.apk** (16 Nov) — ✅ APK 1.1.0 dibuat 4 Des (`StrukKu_v1.1.apk`); diunggah manual 4 Des (98.020.037 byte, sama dengan build lokal) | Dibangun dari kode 16 Nov; semua fitur 22 Nov–4 Des belum ada | Build APK baru dari `6760caf`, naikkan versi (mis. 1.1.0), unggah sebagai file baru |
| **User_Manual_StrukKu.docx** (30 Nov) — ✅ direvisi jadi `User_Manual_StrukKu_v1.1.docx`, diunggah 4 Des ke folder KELOMPOK 6 | Kategori tertulis 6 tanpa **Elektronik**; harga satuan yang bisa diketik belum dijelaskan; letak fitur ditulis "Profil → …", padahal di tab **Fitur**; instalasi merujuk StrukKu_v1.apk yang belum memuat fitur yang dijelaskan; belum ada tangkapan layar (rencana M6 menyebut "dengan tangkapan layar") | Revisi bagian 1.3, 4.3, 5, 6, 2.2 |
| **Laporan_Hasil_Pengujian_StrukKu.docx** (18 Nov) — ✅ `Laporan_Hasil_Pengujian_StrukKu_v1.1.docx` diunggah 4 Des | Masih 140 tes (72 + 68); belum ada hasil akurasi ekstraksi struk (benchmark OCR); tabel akurasi per kategori tanpa Elektronik | Tambah addendum/versi baru dengan 226 tes dan hasil benchmark |
| **Laporan_Penyelesaian_Fase_6_0_StrukKu.docx** (30 Nov) | Merujuk **Berita_Acara_Serah_Terima_StrukKu.docx** yang tidak ada di folder; Lampiran 1 merujuk StrukKu_v1.apk build 1.0.0; manual v1.0 (19 Nov) dan pelatihan (20 Nov) menjelaskan fitur yang baru masuk kode 22 Nov–4 Des | Unggah BAST; selaraskan tanggal/versi APK |
| **Laporan_Kemajuan_Proyek_STRUKKU.docx** (LK-SK-002, 18 Nov) — ✅ `Laporan_Kemajuan_Proyek_StrukKu_LK-SK-003.docx` diunggah 4 Des | Fase 6.0 dan 7.0 masih "belum dimulai"; 140 tes | Buat LK-SK-003 (penutup) |
| **Rekap_Laporan_Mingguan_StrukKu.docx** (18 Nov) — ✅ `Rekap_Laporan_Mingguan_StrukKu_v1.1.docx` diunggah 4 Des | M6 masih "rencana"; belum ada realisasi biaya fase 6.0 (Rp3.714.286, kumulatif Rp39.321.432 = 70,1%) dan 7.0 | Isi realisasi M6 |

## Dokumen fase yang sudah ditandatangani (cukup dicatat di laporan akhir)

| File | Perbedaan dengan kode akhir | Saran |
|---|---|---|
| Laporan_Penyelesaian_Fase_5_0 (18 Nov) | "Source code final" dengan 140 tes; kode berubah setelahnya | Jangan ubah dokumen bertanda tangan; jelaskan perubahan pasca-5.0 di laporan akhir |
| Laporan_Penyelesaian_Fase_4_0 (11 Nov) | Tesseract saja, 6 kategori, endpoint inti | Sama: catatan kondisi saat fase 4.0 |
| Laporan_Penyelesaian_Fase_2_0 (desain, dibekukan 20 Okt) | Skema 4 tabel dan kategori contoh (F&B, Transportasi); kode akhir 11 tabel dan 7 kategori | Catat sebagai perubahan desain (Change Request) di laporan akhir |

Tidak terpengaruh kode (dokumen perencanaan/data, isinya tidak dibaca rinci): Laporan Fase 1.0 [1.1 | 1.2] dan [1.3],
Laporan Fase 3.0 (PDF), Kelompok 6_Projek Manajemen.docx, StrukKu_Project_Proposal.pptx, StrukKu_Project_WBS.mpp,
3.0_fase_3.1_data_sampel.csv, folder Model_StrukKu_3.0.

## Belum ada di folder

- Laporan akhir proyek (WBS 7.1) — ✅ `Laporan_Akhir_Proyek_StrukKu.docx` diunggah 4 Des ke folder KELOMPOK 6
- Materi presentasi akhir dan bukti demo (WBS 7.2–7.3) — ✅ `Presentasi_Akhir_StrukKu.pptx` (13 slide) dan
  `Skenario_dan_Bukti_Demo_StrukKu.docx` diunggah 4 Des. Kolom hasil demo dan tanda tangan diisi saat demo.
  Per 5 Des: demo ke dosen dijadwalkan **Selasa, 8 Desember 2026**; tanggal ini dicantumkan di Laporan Akhir,
  Skenario dan Bukti Demo, dan Laporan Penyelesaian Fase 7.0 (ketiganya diunggah ulang 5 Des, versi lama ke sampah).
  Monitoring 7.2–7.3 masih 75% sampai hasil demo diisi.
- `Laporan_Hasil_Percobaan_Aplikasi_StrukKu.docx` (percobaan aplikasi 1.1.0 pada 10 struk, Jumat 4 Des 2026, 7 halaman) —
  diunggah 6 Des ke folder KELOMPOK 6; mencakup hasil layar Kinerja Model (akurasi kategori 97,4%).
- Berita_Acara_Serah_Terima_StrukKu.docx (dirujuk laporan Fase 6.0) — ✅ dibuat 4 Des di `docs/` (BAST-SK-001/XI/2026,
  bertanggal 20 Nov 2026, isi sesuai laporan Fase 6.0); diunggah 4 Des ke folder KELOMPOK 6

## Aturan penamaan file (4 Des 2026)

Pola: `Jenis_Dokumen_StrukKu[_penanda].ext`, ditulis `StrukKu` (bukan STRUKKU), kata dipisah garis bawah,
tanpa spasi atau kurung siku. Dokumen yang punya lebih dari satu versi diberi penanda versi: `_v1.0` untuk versi
awal dan `_v1.1` untuk revisi 4 Des, sehingga versi lama dan baru langsung terlihat. Laporan kemajuan memakai
nomor dokumennya (`_LK-SK-002`, `_LK-SK-003`). Dokumen yang hanya punya satu versi tidak perlu penanda.

Konektor Drive hanya bisa mengubah file yang diunggah lewat konektor (unggahan 4 Des); semua sudah sesuai pola.
File lain harus diganti nama oleh pemiliknya di Google Drive (klik kanan → Ganti nama):

| Nama sekarang | Nama baru | Keterangan | Pemilik |
|---|---|---|---|
| `User_Manual_StrukKu.docx` | `User_Manual_StrukKu_v1.0.docx` | versi lama dari v1.1 | Fidian (240605110054) |
| `Laporan_Hasil_Pengujian_StrukKu.docx` | `Laporan_Hasil_Pengujian_StrukKu_v1.0.docx` | versi lama dari v1.1 | salsatriz25 |
| `Rekap_Laporan_Mingguan_StrukKu.docx` | `Rekap_Laporan_Mingguan_StrukKu_v1.0.docx` | versi lama dari v1.1 | salsatriz25 |
| `StrukKu_v1.apk` | `StrukKu_v1.0.apk` | versi lama dari v1.1 | salsatriz25 |
| `Laporan_Kemajuan_Proyek_STRUKKU.docx` | `Laporan_Kemajuan_Proyek_StrukKu_LK-SK-002.docx` | laporan periode sebelumnya | Satria (240605110201) |
| `Kelompok 6_Projek Manajemen.docx` | hapus (atau `Project_Charter_StrukKu.docx`) | isi identik dengan Fase 1.0 [1.1 \| 1.2] | Fidian (240605110054) |
| `Laporan_Penyelesaian_Fase_1_0_StrukKu [1.1 \| 1.2].docx` | `Laporan_Penyelesaian_Fase_1_0_StrukKu_1.1-1.2.docx` | tanpa spasi/kurung | satria.salam2005 |
| `Laporan_Penyelesaian_Fase_1_0_StrukKu [1.3].docx` | `Laporan_Penyelesaian_Fase_1_0_StrukKu_1.3.docx` | tanpa spasi/kurung | satria.salam2005 |
| `3.0_fase_3.1_data_sampel.csv` | `Data_Sampel_Fase_3_1_StrukKu.csv` | pola sama | Fidian (240605110054) |

Sudah sesuai pola (tidak perlu diubah): `Laporan_Penyelesaian_Fase_2_0` s.d. `Fase_6_0`, `StrukKu_Project_WBS.mpp`,
`StrukKu_Project_Proposal.pptx`, `Model_StrukKu_3.0`, dan semua unggahan 4 Des (`_v1.1`, `_LK-SK-003`, Laporan Akhir,
Presentasi Akhir, Skenario dan Bukti Demo, BAST). `StrukKu_v1.1.apk` diunggah manual dengan nama itu.

Catatan: monitoring masih mengutip nama lama sebagai bukti; setelah diganti nama, tab "Dokumen Drive" akan mencatat
file dengan nama barunya.

## Catatan lain

- `api.strukku.my.id` tidak bisa di-resolve DNS saat dicek (4 Des). Laporan Fase 6.0 menyebut sewa VPS/domain/SSL 2 bulan.
  Perlu dicek sebelum demo bila aplikasi memakai server VPS.
