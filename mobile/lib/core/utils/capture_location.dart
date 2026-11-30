import 'dart:async';

import 'package:geolocator/geolocator.dart';

/// Posisi HP saat struk difoto (dipakai server untuk menemukan lokasi toko).
class GeoFix {
  const GeoFix(this.lat, this.lon, this.accuracy);

  final double lat;
  final double lon;

  /// Akurasi GPS dalam meter.
  final double accuracy;
}

/// Mengambil posisi HP sekali, tanpa menahan proses scan. Null bila izin
/// ditolak, GPS mati, atau tidak dapat posisi dalam batas waktu.
class CaptureLocation {
  CaptureLocation._();

  static bool _askedThisSession = false;

  static Future<GeoFix?> current(
      {Duration timeout = const Duration(seconds: 8)}) async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return null;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied && !_askedThisSession) {
        _askedThisSession = true;
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        return null;
      }
      Position? pos;
      try {
        pos = await Geolocator.getCurrentPosition(
          locationSettings:
              const LocationSettings(accuracy: LocationAccuracy.high),
        ).timeout(timeout);
      } on TimeoutException {
        pos = await Geolocator.getLastKnownPosition();
        // Posisi terakhir yang sudah lama tidak menggambarkan toko ini.
        if (pos != null &&
            DateTime.now().difference(pos.timestamp) >
                const Duration(minutes: 10)) {
          pos = null;
        }
      }
      if (pos == null) return null;
      return GeoFix(pos.latitude, pos.longitude, pos.accuracy);
    } catch (_) {
      return null;
    }
  }
}
