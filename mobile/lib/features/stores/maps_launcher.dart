import 'package:url_launcher/url_launcher.dart';

/// Membuka Google Maps (aplikasi atau browser) di lokasi toko.
/// Maps mencari nama toko + alamat, karena pencarian Google lebih tepat daripada
/// koordinat hasil OpenStreetMap. Koordinat hanya dipakai bila berasal dari GPS
/// saat memotret di toko, atau bila struk tidak punya alamat. Tanpa API key.
class MapsLauncher {
  const MapsLauncher._();

  /// Merapikan alamat hasil OCR agar mudah dipahami pencarian Google Maps.
  static String cleanAddress(String address) {
    var a = address.replaceAll('\n', ', ');
    // Tanggal/kode kasir, telepon, dan NPWP yang ikut terbaca di belakang alamat.
    a = a.replaceAll(RegExp(r'\b\d{2}\.\d{2}\.\d{2}\s*-\s*\d{2}:\d{2}.*$'), '');
    a = a.replaceAll(
        RegExp(r'\b(telp|tlp|telepon|phone|fax|npwp)\b.*$', caseSensitive: false),
        '');
    a = a.replaceAll(
        RegExp(r'\b(rt|rw)\b\.?\s*\d+(\s*/\s*\d+)?', caseSensitive: false), '');
    // "NO. ," tanpa angka.
    a = a.replaceAll(RegExp(r'\bno\b\.?\s*(?=,|$)', caseSensitive: false), '');
    // Kata yang menempel: "Kec.Turen", "JawaTimur".
    a = a.replaceAllMapped(
        RegExp(r'\b(jl|kec|kel|kab|gg|ds)\.(?=\S)', caseSensitive: false),
        (m) => '${m[1]}. ');
    a = a.replaceAllMapped(RegExp(r'\b(Jawa)(Timur|Barat|Tengah)\b'),
        (m) => '${m[1]} ${m[2]}');
    return a
        .split(',')
        .map((p) => p.replaceAll(RegExp(r'\s+'), ' ').trim())
        .where((p) => p.isNotEmpty)
        .join(', ');
  }

  static Uri searchUri(String merchantName, String? address,
      {double? lat, double? lon, String? source}) {
    final hasAddress = address != null && address.trim().isNotEmpty;
    final query = (lat != null && lon != null && (source == 'gps' || !hasAddress))
        ? '${lat.toStringAsFixed(6)},${lon.toStringAsFixed(6)}'
        : [
            merchantName,
            if (hasAddress) cleanAddress(address)
          ].join(', ');
    return Uri.https(
        'www.google.com', '/maps/search/', {'api': '1', 'query': query});
  }

  /// Mengembalikan false bila tidak ada aplikasi yang bisa membuka tautan.
  static Future<bool> open(String merchantName, String? address,
          {double? lat, double? lon, String? source}) =>
      launchUrl(
          searchUri(merchantName, address, lat: lat, lon: lon, source: source),
          mode: LaunchMode.externalApplication);
}
