import 'package:flutter_test/flutter_test.dart';
import 'package:strukku/features/validation/item_draft.dart';

void main() {
  group('ItemDraft harga satuan bisa diedit', () {
    test('kolom satuan terisi dari struk, atau total / jumlah bila tidak ada', () {
      final fromReceipt =
          ItemDraft(name: 'Mie Instan', price: 14000, quantity: 5, unitPrice: 2800);
      expect(fromReceipt.unitCtl.text, '2.800');

      final derived = ItemDraft(name: 'Susu UHT', price: 33400, quantity: 2);
      expect(derived.unitCtl.text, '16.700');

      expect(ItemDraft(name: '').unitCtl.text, '');
    });

    test('mengubah satuan menghitung ulang total', () {
      final item =
          ItemDraft(name: 'Mie Instan', price: 14000, quantity: 5, unitPrice: 2800);
      item.unitCtl.text = '3.000';
      item.onUnitEdited();
      expect(item.priceCtl.text, '15.000');
      expect(item.unitPrice, 3000);
    });

    test('mengubah total menghitung ulang satuan', () {
      final item =
          ItemDraft(name: 'Mie Instan', price: 14000, quantity: 5, unitPrice: 2800);
      item.priceCtl.text = '10.000';
      item.onTotalEdited();
      expect(item.unitCtl.text, '2.000');
      expect(item.unitPrice, 2000);
    });

    test('mengubah jumlah memakai satuan hasil edit', () {
      final item = ItemDraft(name: 'Telur', price: 28000, quantity: 1);
      item.unitCtl.text = '27.500';
      item.onUnitEdited();
      expect(item.priceCtl.text, '27.500');

      item.setQuantity(3);
      expect(item.priceCtl.text, '82.500');
      expect(item.unitCtl.text, '27.500');
    });

    test('mengosongkan satuan tidak mengubah total', () {
      final item =
          ItemDraft(name: 'Roti', price: 12500, quantity: 1, unitPrice: 12500);
      item.unitCtl.text = '';
      item.onUnitEdited();
      expect(item.unitPrice, isNull);
      expect(item.priceCtl.text, '12.500');
    });

    test('mengosongkan total mengosongkan satuan', () {
      final item =
          ItemDraft(name: 'Roti', price: 12500, quantity: 1, unitPrice: 12500);
      item.priceCtl.text = '';
      item.onTotalEdited();
      expect(item.unitCtl.text, '');
      expect(item.unitPrice, isNull);
    });
  });
}
