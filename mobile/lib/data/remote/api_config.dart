import 'package:flutter/foundation.dart';

/// Konfigurasi koneksi ke backend FastAPI (strukku_backend).
///
/// Jalankan backend dengan `--host 0.0.0.0` (atau dobel klik
/// `jalankan_server.bat` di folder backend).
///
/// Alamat server dipilih berurutan:
///  1. `--dart-define=API_BASE_URL=...` (bila diisi saat build, selalu dipakai);
///  2. alamat yang terakhir berhasil / diisi manual (disimpan di HP);
///  3. bawaan platform: emulator Android http://10.0.2.2:8000,
///     Windows / Web / iOS sim. http://127.0.0.1:8000.
///
/// HP fisik tidak perlu mengetik IP laptop: bila alamat tersimpan tidak bisa
/// dihubungi (mis. laptop pindah Wi-Fi), [ServerLocator] mencari server di
/// jaringan yang sama secara otomatis lalu menyimpan alamat barunya.
class ApiConfig {
  ApiConfig._();

  static const String _override = String.fromEnvironment('API_BASE_URL');

  static String? _current;

  /// true bila alamat dikunci lewat --dart-define (pencarian otomatis dimatikan).
  static bool get isFixed => _override.isNotEmpty;

  static String get defaultBaseUrl {
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  /// Alamat server tanpa prefix API, tanpa garis miring di akhir.
  static String get baseUrl {
    if (isFixed) return normalize(_override);
    return _current ?? defaultBaseUrl;
  }

  static set baseUrl(String value) => _current = normalize(value);

  /// "192.168.1.5" -> "http://192.168.1.5:8000"; buang "/" dan "/api/v1" di akhir.
  static String normalize(String value) {
    var v = value.trim();
    if (!v.startsWith('http://') && !v.startsWith('https://')) v = 'http://$v';
    v = v.replaceAll(RegExp(r'/+$'), '');
    if (v.endsWith(apiPrefix)) v = v.substring(0, v.length - apiPrefix.length);
    final uri = Uri.tryParse(v);
    if (uri != null && uri.scheme == 'http' && !uri.hasPort) {
      v = uri.replace(port: 8000).toString().replaceAll(RegExp(r'/+$'), '');
    }
    return v;
  }

  /// Prefix semua endpoint backend (settings.API_PREFIX di backend).
  static const String apiPrefix = '/api/v1';

  static const Duration timeout = Duration(seconds: 20);

  /// Klasifikasi / unggah gambar bisa lebih lama.
  static const Duration longTimeout = Duration(seconds: 60);
}
