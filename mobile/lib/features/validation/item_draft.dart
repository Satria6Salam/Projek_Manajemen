import 'package:flutter/material.dart';

import '../../core/constants/app_config.dart';
import '../../core/utils/formatters.dart';

/// Satu baris barang yang sedang diedit di halaman Koreksi & Validasi.
class ItemDraft {
  ItemDraft({
    required String name,
    double? price,
    this.categoryId,
    this.confidence,
    this.quantity = 1,
    this.unitPrice,
    this.predictedCategoryId,
    this.predictionSource,
    this.priceCorrected = false,
    this.nameCorrected = false,
    this.suspicious = false,
    this.uncertainWords = const <String>[],
  })  : originalCategoryId = categoryId,
        nameCtl = TextEditingController(text: name),
        priceCtl =
            TextEditingController(text: price == null ? '' : Fmt.number(price)),
        unitCtl = TextEditingController(
            text: _unitText(unitPrice, price, quantity));

  final TextEditingController nameCtl;

  /// Harga total baris (qty x harga satuan).
  final TextEditingController priceCtl;

  /// Harga satuan yang bisa diedit pengguna. Selalu sinkron dengan [priceCtl]
  /// dan [quantity]: mengubah satuan menghitung ulang total, dan sebaliknya.
  final TextEditingController unitCtl;

  /// Teks awal kolom harga satuan: dari struk bila ada, kalau tidak total / jumlah.
  static String _unitText(double? unit, double? total, int quantity) {
    final value = unit ?? (total != null && total > 0 && quantity > 0
        ? total / quantity
        : null);
    return value == null || value <= 0 ? '' : Fmt.number(value);
  }

  /// Kategori terpilih saat ini (null = belum dipilih).
  int? categoryId;

  /// Kategori prediksi awal (null jika item ditambah manual / tanpa prediksi).
  int? originalCategoryId;

  /// confidence_score prediksi ML (null untuk item manual).
  double? confidence;

  /// Jumlah barang (dibaca server dari struk, bisa diubah pengguna).
  int quantity;

  /// Harga satuan dari struk (null bila tidak tercetak / tidak terbaca).
  double? unitPrice;

  /// Kategori & sumber prediksi server, dikirim balik saat menyimpan.
  int? predictedCategoryId;
  String? predictionSource;

  /// Harga diubah otomatis karena diduga salah baca OCR (dari server).
  final bool priceCorrected;

  /// Nama diperbaiki otomatis (huruf hilang / koreksi pengguna sebelumnya).
  final bool nameCorrected;

  /// Tampak janggal menurut server (harga tidak lazim / sisa angka di nama).
  final bool suspicious;

  /// Kata yang diragukan OCR (dari server).
  final List<String> uncertainWords;

  /// Kata ragu yang masih ada di nama (hilang setelah pengguna membetulkannya).
  List<String> get pendingWords {
    final words = nameCtl.text.split(RegExp(r'\s+')).toSet();
    return [
      for (final w in uncertainWords)
        if (words.contains(w)) w
    ];
  }

  /// Ada angka/nama yang diubah otomatis atau janggal -> tanda "cek struk".
  bool get autoCorrected =>
      priceCorrected || nameCorrected || suspicious || pendingWords.isNotEmpty;

  /// Nama terakhir yang sudah ditebak kategorinya (hindari tebakan berulang).
  String? guessedFor;

  double get price => Fmt.parseAmount(priceCtl.text) ?? 0;

  /// Ubah jumlah; bila harga satuan diketahui, harga total ikut dihitung ulang.
  void setQuantity(int value) {
    final int next = value < 1 ? 1 : (value > 9999 ? 9999 : value);
    final double? unit =
        unitPrice ?? (quantity > 0 && price > 0 ? price / quantity : null);
    quantity = next;
    if (unit != null) {
      unitPrice = unit;
      priceCtl.text = Fmt.number((unit * next).round());
      unitCtl.text = Fmt.number(unit);
    }
  }

  /// Pengguna mengetik harga satuan: harga total = satuan x jumlah.
  void onUnitEdited() {
    final unit = Fmt.parseAmount(unitCtl.text);
    if (unit == null || unit <= 0) {
      unitPrice = null;
      return;
    }
    unitPrice = unit;
    priceCtl.text = Fmt.number((unit * quantity).round());
  }

  /// Pengguna mengetik harga total: harga satuan = total / jumlah.
  void onTotalEdited() {
    final total = price;
    if (total <= 0) {
      unitPrice = null;
      unitCtl.text = '';
      return;
    }
    final unit = total / quantity;
    unitPrice = unit;
    unitCtl.text = Fmt.number(unit);
  }

  /// true jika pengguna mengganti kategori hasil prediksi (is_user_corrected).
  bool get isUserCorrected =>
      originalCategoryId != null &&
      categoryId != null &&
      categoryId != originalCategoryId;

  /// Perlu diperiksa: kategori belum dipilih, atau confidence di bawah ambang
  /// dan belum dikoreksi pengguna. (Ambang: AppConfig.lowConfidenceThreshold)
  bool get needsCheck {
    if (categoryId == null) return true;
    final c = confidence;
    return c != null &&
        c < AppConfig.lowConfidenceThreshold &&
        !isUserCorrected;
  }

  void dispose() {
    nameCtl.dispose();
    priceCtl.dispose();
    unitCtl.dispose();
  }
}
