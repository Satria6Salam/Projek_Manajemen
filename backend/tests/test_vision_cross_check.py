"""Model vision lokal dicek silang dengan OCR: dipakai hanya bila angkanya tercetak."""
from datetime import datetime

from PIL import Image

from app.integrations.ocr.base import OCREngine, OcrCandidate, OcrResult
from app.integrations.parser.base import ParsedItem, ParsedReceipt
from app.integrations.parser.regex_parser import RegexReceiptParser
from app.services.receipt_reader import grounding, read_receipt

# OCR salah baca: "Kabel Serabut" -> "Kabel Segar t", 13.000 -> 18.000 (total jadi tidak cocok).
OCR_TEXT = """TOKO LISTRIK JAYA
Jl. Merdeka No. 5 Malang
19/10/2026 11:19
Kabel Segar t 2 x 6.500 18.000
Stop Kontak 25.000
TOTAL 38.000
"""


class StubOCR(OCREngine):
    name = "stub"

    def extract(self, image):
        return OcrResult(OCR_TEXT, [], False, [OcrCandidate(OCR_TEXT, 1.0, False, "RapidOCR")])

    def extract_text(self, image):
        return OCR_TEXT

    def status(self):
        return {"ready": True}


class StubVision:
    cross_check = True
    label = "Vision lokal (stub)"
    timeout = 5

    def __init__(self, parsed):
        self.parsed = parsed

    def extract(self, image):
        return (self.parsed, None) if self.parsed else None


def _vision(prices, total=38000, names=("Kabel Serabut", "Stop Kontak")):
    return ParsedReceipt(
        merchant_name="Toko Listrik Jaya", merchant_address=None,
        transaction_date=datetime(2026, 10, 19, 11, 19), total_amount=total,
        items=[ParsedItem(n, p, quantity=q, unit_price=p / q) for n, p, q in zip(names, prices, (2, 1))],
    )


IMG = Image.new("RGB", (50, 50), "white")


def test_grounding_allows_one_digit_ocr_error():
    assert grounding(_vision([13000, 25000]), [OCR_TEXT]) == 1.0
    assert grounding(_vision([99000, 25000], total=124000), [OCR_TEXT]) < 0.85


def test_vision_used_when_consistent_and_grounded():
    r = read_receipt(IMG, StubOCR(), RegexReceiptParser(), vision=StubVision(_vision([13000, 25000])))
    assert r.label.startswith("Vision lokal")
    assert [(i.name, i.price) for i in r.parsed.items] == [("Kabel Serabut", 13000), ("Stop Kontak", 25000)]
    assert r.consistent
    # Alamat yang tidak dibaca model diisi dari OCR.
    assert r.parsed.merchant_address and "Merdeka" in r.parsed.merchant_address


def test_vision_rejected_when_numbers_not_printed():
    # Model "mengarang" harga yang tidak ada di struk -> tetap memakai OCR.
    fake = _vision([99000, 25000], total=124000)
    r = read_receipt(IMG, StubOCR(), RegexReceiptParser(), vision=StubVision(fake))
    assert r.label == "RapidOCR"
    assert r.parsed.total_amount == 38000
    assert "total" in r.review_fields


def test_vision_failure_falls_back_to_ocr():
    r = read_receipt(IMG, StubOCR(), RegexReceiptParser(), vision=StubVision(None))
    assert r.label == "RapidOCR" and r.parsed.total_amount == 38000


def test_vision_rejected_when_total_is_amount_paid():
    # Model mengambil angka "Bayar" (50.000) sebagai total; subtotal tetap cocok dgn barang.
    paid = _vision([13000, 25000], total=50000)
    paid.subtotal_amount = 38000
    r = read_receipt(IMG, StubOCR(), RegexReceiptParser(), vision=StubVision(paid))
    assert r.label == "RapidOCR"
    assert r.parsed.total_amount == 38000


def test_truncated_vision_name_completed_from_ocr():
    from app.services.receipt_reader import _fuse_item_names

    vision = ParsedReceipt(None, None, None, 3000, [ParsedItem("PIN HEADER FEMALE STRIP SINGLE R", 3000)])
    ocr = ParsedReceipt(None, None, None, 3000,
                        [ParsedItem("PIN HEADER FEMALE STRIP SINGLE ROW 1X40 2.54MM BLACK HITAM", 3000)])
    _fuse_item_names(vision, [ocr])
    assert vision.items[0].name == "PIN HEADER FEMALE STRIP SINGLE ROW 1X40 2.54MM BLACK HITAM"
