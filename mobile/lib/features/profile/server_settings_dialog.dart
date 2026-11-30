import 'package:flutter/material.dart';

import '../../core/constants/app_colors.dart';
import '../../data/remote/api_config.dart';
import '../../data/remote/server_locator.dart';

/// Status & pengaturan alamat server. Biasanya tidak perlu disentuh: aplikasi
/// mencari server otomatis di Wi-Fi yang sama. Isian manual hanya cadangan
/// (mis. jaringan kampus yang memblokir pencarian).
class ServerSettingsDialog extends StatefulWidget {
  const ServerSettingsDialog({super.key});

  static Future<void> show(BuildContext context) => showDialog<void>(
      context: context, builder: (_) => const ServerSettingsDialog());

  @override
  State<ServerSettingsDialog> createState() => _ServerSettingsDialogState();
}

class _ServerSettingsDialogState extends State<ServerSettingsDialog> {
  late final TextEditingController _manual =
      TextEditingController(text: ApiConfig.baseUrl);
  bool _busy = false;
  String? _message;
  bool _ok = false;

  @override
  void initState() {
    super.initState();
    _check();
  }

  @override
  void dispose() {
    _manual.dispose();
    super.dispose();
  }

  Future<void> _check() async {
    setState(() {
      _busy = true;
      _message = 'Memeriksa koneksi...';
    });
    final ok = await ServerLocator.isStrukku(ApiConfig.baseUrl);
    if (!mounted) return;
    setState(() {
      _busy = false;
      _ok = ok;
      _message = ok ? 'Terhubung.' : 'Server belum terhubung.';
    });
  }

  Future<void> _search() async {
    setState(() {
      _busy = true;
      _message = 'Mencari server di jaringan ini...';
    });
    final found = await ServerLocator.ensure(force: true);
    if (!mounted) return;
    setState(() {
      _busy = false;
      _ok = found != null;
      if (found != null) _manual.text = found;
      _message = found != null
          ? 'Server ditemukan: $found'
          : 'Server tidak ditemukan. Pastikan laptop menjalankan '
              'jalankan_server.bat dan HP di Wi-Fi/hotspot yang sama.';
    });
  }

  Future<void> _saveManual() async {
    setState(() {
      _busy = true;
      _message = 'Menghubungi ${ApiConfig.normalize(_manual.text)}...';
    });
    final ok = await ServerLocator.setManual(_manual.text);
    if (!mounted) return;
    setState(() {
      _busy = false;
      _ok = ok;
      _message = ok
          ? 'Tersimpan dan terhubung.'
          : 'Alamat itu tidak menjawab sebagai server STRUKKU.';
    });
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Koneksi server'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ValueListenableBuilder<String>(
              valueListenable: ServerLocator.current,
              builder: (_, url, __) => Text('Alamat: $url',
                  style: const TextStyle(fontWeight: FontWeight.w700)),
            ),
            const SizedBox(height: 8),
            Row(children: [
              if (_busy)
                const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2))
              else
                Icon(_ok ? Icons.check_circle : Icons.error_outline,
                    size: 18,
                    color: _ok ? AppColors.primary : AppColors.danger),
              const SizedBox(width: 8),
              Expanded(child: Text(_message ?? '')),
            ]),
            if (ApiConfig.isFixed) ...[
              const SizedBox(height: 8),
              const Text(
                  'Alamat dikunci saat build (API_BASE_URL), pencarian otomatis mati.',
                  style: TextStyle(fontSize: 12, color: AppColors.textGrey)),
            ] else ...[
              const SizedBox(height: 16),
              const Text(
                  'Aplikasi mencari server otomatis ketika Wi-Fi berganti. '
                  'Isi manual hanya bila pencarian gagal:',
                  style: TextStyle(fontSize: 12, color: AppColors.textGrey)),
              const SizedBox(height: 8),
              TextField(
                controller: _manual,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(
                    isDense: true,
                    border: OutlineInputBorder(),
                    hintText: '192.168.1.10'),
              ),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Tutup')),
        if (!ApiConfig.isFixed) ...[
          TextButton(
              onPressed: _busy ? null : _saveManual,
              child: const Text('Simpan manual')),
          FilledButton(
              onPressed: _busy ? null : _search,
              child: const Text('Cari otomatis')),
        ],
      ],
    );
  }
}
