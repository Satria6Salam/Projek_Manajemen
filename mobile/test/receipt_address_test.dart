import 'package:flutter_test/flutter_test.dart';
import 'package:strukku/core/utils/receipt_parser.dart';
import 'package:strukku/data/remote/api_config.dart';

void main() {
  String? addressOf(String text) => ReceiptParser.parse(text).merchantAddress;

  test('alamat beberapa baris, telepon dibuang, kota dikenali', () {
    expect(
        addressOf('INDOMARET\nJL. GAJAYANA NO 50\nMALANG - JAWA TIMUR\n'
            '21.10.2026 14:32\nTEH 5.000\nTOTAL 5.000'),
        'JL. GAJAYANA No. 50, MALANG - JAWA TIMUR');
    expect(
        addressOf('TOKO MAJU JAYA\nJ1. Merdeka N0.12 Telp 0341-555123\n'
            'Kec. Klojen, Kota Malang 65111\nKasir: Ani\nTEH 5.000\nTOTAL 5.000'),
        'Jl. Merdeka No. 12, Kec. Klojen, Kota Malang 65111');
  });

  test('tanda baca OCR dan salah baca Raya', () {
    expect(ReceiptParser.cleanAddressLine('J1、Joyosuko Metro Gg.2R No 60'),
        'Jl. Joyosuko Metro Gg.2R No. 60');
    expect(ReceiptParser.cleanAddressLine('Jl. Paya Sulfat No. 88'),
        'Jl. Raya Sulfat No. 88');
  });

  test('alamat server dinormalkan', () {
    expect(ApiConfig.normalize('192.168.1.10'), 'http://192.168.1.10:8000');
    expect(ApiConfig.normalize('http://10.0.0.5:8000/api/v1/'),
        'http://10.0.0.5:8000');
    expect(
        ApiConfig.normalize('https://api.contoh.id'), 'https://api.contoh.id');
  });
}
