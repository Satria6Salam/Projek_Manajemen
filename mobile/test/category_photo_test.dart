import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:strukku/core/widgets/photo_card.dart';

void main() {
  test('Elektronik punya foto sendiri, bukan foto "lainnya"', () {
    final path = categoryPhoto('Elektronik');
    expect(path, 'assets/images/cat_elektronik.jpg');
    expect(path, isNot(categoryPhoto('Lainnya')));
    expect(File(path).existsSync(), isTrue);
  });

  test('semua foto kategori ada di folder assets', () {
    for (final name in [
      'Makanan',
      'Minuman',
      'Kebutuhan Rumah Tangga',
      'Perawatan Diri',
      'Kesehatan',
      'Elektronik',
      'Lainnya',
    ]) {
      expect(File(categoryPhoto(name)).existsSync(), isTrue, reason: name);
    }
  });
}
