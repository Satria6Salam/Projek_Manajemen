import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'api_config.dart';

/// Menemukan server STRUKKU di jaringan yang sama secara otomatis.
///
/// Urutan saat alamat tersimpan tidak bisa dihubungi:
///  1. UDP broadcast `STRUKKU_DISCOVER` ke port 8765 -> server menjawab (cepat, <2 dtk);
///  2. bila broadcast diblokir router, pindai alamat se-subnet (x.x.x.1-254) di port 8000.
/// Alamat yang berhasil disimpan, sehingga pindah Wi-Fi tidak perlu diatur ulang.
class ServerLocator {
  ServerLocator._();

  static const String _prefsKey = 'api_base_url';
  static const int discoveryPort = 8765;
  static const int httpPort = 8000;

  static Future<String?>? _running;

  /// Pemberi tahu UI bila alamat server berubah.
  static final ValueNotifier<String> current = ValueNotifier(ApiConfig.baseUrl);

  /// Muat alamat tersimpan (panggil sekali saat aplikasi mulai).
  static Future<void> load() async {
    if (ApiConfig.isFixed) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      final saved = prefs.getString(_prefsKey);
      if (saved != null && saved.isNotEmpty) ApiConfig.baseUrl = saved;
    } catch (_) {}
    current.value = ApiConfig.baseUrl;
  }

  static Future<void> _save(String url) async {
    ApiConfig.baseUrl = url;
    current.value = ApiConfig.baseUrl;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_prefsKey, ApiConfig.baseUrl);
    } catch (_) {}
  }

  /// Simpan alamat yang diisi pengguna (setelah dicek bisa dihubungi).
  static Future<bool> setManual(String value) async {
    final url = ApiConfig.normalize(value);
    if (!await isStrukku(url)) return false;
    await _save(url);
    return true;
  }

  /// true bila `baseUrl` menjawab /health sebagai server STRUKKU.
  static Future<bool> isStrukku(String baseUrl,
      {Duration timeout = const Duration(seconds: 3)}) async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl${ApiConfig.apiPrefix}/health'))
          .timeout(timeout);
      if (res.statusCode != 200) return false;
      final data = jsonDecode(res.body);
      return data is Map &&
          (data['service']?.toString().toUpperCase().contains('STRUKKU') ??
              false);
    } catch (_) {
      return false;
    }
  }

  /// Pastikan alamat server bisa dihubungi; bila tidak, cari ulang.
  /// Mengembalikan alamat yang berhasil, atau null bila server tidak ditemukan.
  static Future<String?> ensure({bool force = false}) {
    return _running ??= _ensure(force).whenComplete(() => _running = null);
  }

  static Future<String?> _ensure(bool force) async {
    if (ApiConfig.isFixed) return ApiConfig.baseUrl;
    if (!force && await isStrukku(ApiConfig.baseUrl)) return ApiConfig.baseUrl;
    if (kIsWeb) return null;
    final found = await _broadcast() ?? await _scanSubnets();
    if (found != null) {
      await _save(found);
      return found;
    }
    // Emulator / desktop: coba alamat bawaan.
    if (ApiConfig.baseUrl != ApiConfig.defaultBaseUrl &&
        await isStrukku(ApiConfig.defaultBaseUrl)) {
      await _save(ApiConfig.defaultBaseUrl);
      return ApiConfig.defaultBaseUrl;
    }
    return null;
  }

  static Future<List<InternetAddress>> _localIPv4() async {
    try {
      final interfaces = await NetworkInterface.list(
          type: InternetAddressType.IPv4, includeLoopback: false);
      return [
        for (final i in interfaces)
          for (final a in i.addresses)
            if (!a.isLoopback && !a.isLinkLocal) a
      ];
    } catch (_) {
      return const [];
    }
  }

  static Future<String?> _broadcast() async {
    RawDatagramSocket? socket;
    try {
      socket = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
      socket.broadcastEnabled = true;
      final completer = Completer<String?>();
      socket.listen((event) {
        if (event != RawSocketEvent.read || completer.isCompleted) return;
        final packet = socket?.receive();
        if (packet == null) return;
        try {
          final data = jsonDecode(utf8.decode(packet.data));
          if (data is Map && data['app'] == 'strukku') {
            final port = data['port'] ?? httpPort;
            completer.complete('http://${packet.address.address}:$port');
          }
        } catch (_) {}
      });
      final targets = <InternetAddress>{
        InternetAddress('255.255.255.255'),
        for (final a in await _localIPv4())
          InternetAddress(
              '${a.address.substring(0, a.address.lastIndexOf('.'))}.255'),
      };
      final payload = utf8.encode('STRUKKU_DISCOVER');
      // Kirim beberapa kali: paket UDP pertama kadang hilang di Wi-Fi.
      for (var attempt = 0; attempt < 3 && !completer.isCompleted; attempt++) {
        for (final t in targets) {
          try {
            socket.send(payload, t, discoveryPort);
          } catch (_) {}
        }
        await Future.any([
          completer.future,
          Future<void>.delayed(const Duration(milliseconds: 700)),
        ]);
      }
      if (!completer.isCompleted) return null;
      final url = await completer.future;
      return url != null && await isStrukku(url) ? url : null;
    } catch (_) {
      return null;
    } finally {
      socket?.close();
    }
  }

  /// Cadangan bila broadcast diblokir: cek port 8000 di semua alamat se-subnet /24.
  static Future<String?> _scanSubnets() async {
    for (final own in await _localIPv4()) {
      final prefix = own.address.substring(0, own.address.lastIndexOf('.'));
      final hosts = [
        for (var i = 1; i < 255; i++)
          if ('$prefix.$i' != own.address) '$prefix.$i'
      ];
      const batch = 48;
      for (var start = 0; start < hosts.length; start += batch) {
        final slice = hosts.sublist(
            start, start + batch > hosts.length ? hosts.length : start + batch);
        final open = await Future.wait(slice.map(_portOpen));
        for (var i = 0; i < slice.length; i++) {
          if (!open[i]) continue;
          final url = 'http://${slice[i]}:$httpPort';
          if (await isStrukku(url)) return url;
        }
      }
    }
    return null;
  }

  static Future<bool> _portOpen(String host) async {
    try {
      final s = await Socket.connect(host, httpPort,
          timeout: const Duration(milliseconds: 400));
      s.destroy();
      return true;
    } catch (_) {
      return false;
    }
  }
}
