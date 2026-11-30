import 'package:url_launcher/url_launcher.dart';

/// Membuka Google Maps (aplikasi atau browser) di lokasi toko.
/// Bila server sudah menemukan koordinat toko (GPS saat memotret / alamat struk /
/// cabang terdekat di peta), Maps langsung menunjuk titik itu; bila belum,
/// Maps mencari nama toko + alamat. Tanpa API key.
class MapsLauncher {
  const MapsLauncher._();

  static Uri searchUri(String merchantName, String? address,
      {double? lat, double? lon}) {
    final query = (lat != null && lon != null)
        ? '${lat.toStringAsFixed(6)},${lon.toStringAsFixed(6)}'
        : [
            merchantName,
            if (address != null && address.trim().isNotEmpty) address
          ].join(', ');
    return Uri.https(
        'www.google.com', '/maps/search/', {'api': '1', 'query': query});
  }

  /// Mengembalikan false bila tidak ada aplikasi yang bisa membuka tautan.
  static Future<bool> open(String merchantName, String? address,
          {double? lat, double? lon}) =>
      launchUrl(searchUri(merchantName, address, lat: lat, lon: lon),
          mode: LaunchMode.externalApplication);
}
