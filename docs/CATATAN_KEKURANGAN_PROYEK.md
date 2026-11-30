# Catatan kekurangan proyek STRUKKU (Kelompok 6)

Sumber: spreadsheet *Project Monitoring Detail Report – Kelompok 1-10*, tab **K6 StrukKu**
(tanggal laporan 30 November 2026), dibandingkan dengan isi folder proyek dan kode saat ini.
Bagian yang saya simpulkan sendiri (bukan tertulis di spreadsheet) diberi tanda **[perlu dicek]**.

## 1. Posisi saat ini

| Tahap | Bobot | Realisasi | Status |
|---|---|---|---|
| Persiapan | 15% | 100% | Selesai |
| Penghitungan Sumber Daya | 10% | 100% | Selesai |
| Pelaksanaan | 50% | 100% | Selesai |
| Laporan | 15% | 69,5% | Belum selesai (1 dari 4 kegiatan) |
| Penutup | 10% | 0% | Belum diisi (0 dari 2) |
| **Total** | 100% | **85,4%** | Deviasi **−14,6%** (16 dari 21 kegiatan) |

Jadwal tahap terakhir (M6) berakhir **25 November 2026**, jadi lima kegiatan di bawah sudah
**terlambat sekitar 5 hari** per tanggal laporan.

## 2. Yang masih kurang

### A. Kegiatan yang belum dikerjakan / belum diisi (semua jadwal 19–25 Nov)

| No | Kegiatan | Kode WBS | PIC | Yang dibutuhkan sebagai bukti |
|---|---|---|---|---|
| 18 | Panduan penggunaan (user manual) | 6.1 | Reza | Dokumen panduan pengguna aplikasi |
| 19 | Laporan akhir proyek | 7.1 | Tim | Laporan akhir (ringkasan hasil, biaya, pelajaran) |
| 20 | Pelatihan pengguna dan berita acara handover | 6.2 | Tim | Berita acara handover + bukti pelatihan |
| 21 | Demo aplikasi dan presentasi akhir | 7.2–7.3 | Tim | Bukti demo dan berkas presentasi |

Kolom *Realisasi %*, *Status*, dan *Bukti / keterangan* keempatnya masih kosong di spreadsheet.

### B. Kegiatan terlambat

- **No 16 – Koordinasi dan laporan mingguan** (PIC Satria): realisasi 85% dari rencana 100%.
  Kekurangannya: rekap mingguan baru mencakup **M1–M5** (ada rencana M6, tetapi belum ada
  rekap M6), dan laporan kemajuan terakhir adalah **LK-SK-002** (5 dari 7 tahap). Dibutuhkan
  rekap M6 dan laporan kemajuan penutup (mis. LK-SK-003) yang menyatakan semua tahap selesai.

### C. Hal yang perlu dirapikan di laporan **[perlu dicek]**

1. **Angka pengujian di laporan sudah usang.** Laporan fase 5.0 / hasil pengujian mencatat
   *140 tes* (72 backend + 68 Flutter). Sekarang ada **126 tes backend + 92 tes Flutter**.
   Akurasi ekstraksi struk juga sudah diukur ulang dengan benchmark (total benar 94–95%,
   barang F1 92–94%) dan belum ada di laporan.
2. **Fitur baru belum tercatat di laporan mana pun:** OCR gabungan (RapidOCR + Tesseract + ML
   Kit), koneksi server otomatis saat ganti Wi-Fi, lokasi toko (GPS + OpenStreetMap), kamera
   anti-goyang dan wajib foto ulang, serta model AI lokal opsional. Laporan akhir sebaiknya
   memuatnya, termasuk hasil benchmark dan alasan model lokal dimatikan (±3,5 menit per struk
   tanpa GPU).
3. **Versi yang dikumpulkan tidak sama dengan versi terbaru.** `StrukKu_v1.apk` (16 Nov) dibuat
   sebelum fitur di poin 2. Kode terbaru **belum di-commit** dan belum ada di repositori GitHub
   (`Satria6Salam/Projek_Manajemen`), sehingga bukti repositori untuk laporan akhir belum
   mencerminkan hasil akhir.
4. **Backend di VPS belum tentu menjalankan kode terbaru.** VPS (Ubuntu 22.04, 2 vCPU, 2 GB RAM)
   perlu: migrasi database baru (`0011_store_location`), paket RapidOCR (butuh memori lebih
   besar dari Tesseract saja), dan akses internet keluar untuk pencarian lokasi. RAM 2 GB
   berisiko untuk RapidOCR + Tesseract bersamaan; uji dulu sebelum demo.
5. **Dokumen yang hilang dari folder** (sudah dicatat spreadsheet): Progres Task 4.0 dan
   `Progres Task 3.0 [3.1].csv`. Pastikan rujukan di laporan akhir memakai nama berkas yang ada.
6. **Folder `docs/laporan` di repositori** baru berisi laporan fase 1.0–4.0. Laporan fase 5.0,
   hasil pengujian, rekap mingguan, dan laporan kemajuan hanya ada di OneDrive/Drive.
7. **Anggaran:** serapan kumulatif per M5 Rp35.607.146 (63,5% dari RAB Rp56,1 juta). Laporan
   akhir perlu realisasi biaya penuh dan sisa cadangan (Rp2.250.000).

## 3. Urutan pengerjaan yang disarankan

1. **Demo + presentasi (No 21):** tentukan jadwal, siapkan skenario (daftar → pindai → validasi →
   simpan → Lokasi toko), uji di HP dan di VPS.
2. **User manual (No 18):** bisa disusun dari `README.md` dan `mobile/README.md` yang sudah
   diperbarui, ditambah tangkapan layar di `docs/tampilan_aplikasi`.
3. **Pelatihan + berita acara handover (No 20):** ikut dengan sesi demo.
4. **Laporan akhir (No 19):** setelah poin 1–3, gabungkan dengan perbaikan di bagian 2.C.
5. **Rekap M6 dan laporan kemajuan penutup (No 16):** terakhir, setelah semua kegiatan terisi.
6. Commit dan push kode terbaru, lalu isi kolom *Bukti / keterangan* di spreadsheet.
