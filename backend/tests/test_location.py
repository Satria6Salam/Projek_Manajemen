from datetime import datetime, timedelta

from app.db.session import SessionLocal
from app.integrations.geo.nominatim import Place
from app.services import location_service as ls

MALANG_ADDR = (-7.9466, 112.6150)  # Jl. Gajayana, Malang
INDOMARET_BRANCH = (-7.9470, 112.6153)
SURABAYA = (-7.2575, 112.7521)


class FakeGeocoder:
    def __init__(self):
        self.calls = []

    def search(self, query, near=None, radius_deg=0.03):
        self.calls.append(("search", query, near))
        q = query.lower()
        if "gajayana" in q:
            return [Place(*MALANG_ADDR, "Jalan Gajayana, Dinoyo, Lowokwaru, Malang, Jawa Timur, Indonesia")]
        if q == "indomaret" and near is not None:
            far = Place(-7.99, 112.63, "Indomaret, Jalan Lain, Malang")
            return [far, Place(*INDOMARET_BRANCH, "Indomaret, 50, Jalan Gajayana, Malang")]
        return []

    def reverse(self, lat, lon):
        return Place(lat, lon, "Indomaret, 50, Jalan Gajayana, Dinoyo, Lowokwaru, Malang, Jawa Timur, 65144, Indonesia")


def test_address_queries_drop_noise():
    qs = ls.address_queries("JL. GAJAYANA NO 50 RT 02/RW 03, Kec. Lowokwaru, Malang Telp 0341-123")
    assert qs[0].startswith("Jalan GAJAYANA")
    assert all("telp" not in q.lower() and "rt 02" not in q.lower() for q in qs)
    assert any("NO 50" not in q for q in qs)


def test_branch_nearest_to_receipt_address(client):
    db = SessionLocal()
    try:
        loc = ls.locate(db, FakeGeocoder(), "INDOMARET", "Jl. Gajayana No 50 Malang")
        assert loc.source == "nama_toko"
        assert (loc.lat, loc.lon) == INDOMARET_BRANCH
    finally:
        db.close()


def test_gps_used_when_photographed_at_store(client):
    db = SessionLocal()
    now = datetime(2026, 11, 29, 12, 0)
    try:
        loc = ls.locate(db, FakeGeocoder(), "Warung Bu Sri", "Jl. Gajayana Malang",
                        device=(-7.9468, 112.6149), device_accuracy=12,
                        transaction_date=now - timedelta(minutes=10), now=now)
        assert loc.source == "gps" and abs(loc.lat - -7.9468) < 1e-6
    finally:
        db.close()


def test_gps_ignored_for_old_receipt_or_far_away(client):
    db = SessionLocal()
    now = datetime(2026, 11, 29, 12, 0)
    try:
        old = ls.locate(db, FakeGeocoder(), "Warung Bu Sri", "Jl. Gajayana Malang", device=SURABAYA,
                        device_accuracy=10, transaction_date=now - timedelta(days=3), now=now)
        assert old.source == "alamat"
        # Waktu dekat tetapi GPS jauh dari alamat struk (difoto di rumah di kota lain).
        far = ls.locate(db, FakeGeocoder(), "Warung Bu Sri", "Jl. Gajayana Malang", device=SURABAYA,
                        device_accuracy=10, transaction_date=now, now=now)
        assert far.source == "alamat"
    finally:
        db.close()


def test_missing_address_filled_from_map(client):
    db = SessionLocal()
    now = datetime(2026, 11, 29, 12, 0)
    try:
        loc = ls.locate(db, FakeGeocoder(), "Warung Bu Sri", None, device=MALANG_ADDR,
                        device_accuracy=10, transaction_date=now, now=now)
        assert loc.source == "gps"
        assert loc.address == "Jalan Gajayana 50, Dinoyo, Lowokwaru, Malang"
    finally:
        db.close()


def test_cache_prevents_repeat_lookup(client):
    db = SessionLocal()
    try:
        geo = FakeGeocoder()
        ls.locate(db, geo, None, "Jl. Gajayana Kota Malang")
        n = len(geo.calls)
        ls.locate(db, geo, None, "Jl. Gajayana Kota Malang")
        assert len(geo.calls) == n
    finally:
        db.close()


def test_area_result_is_not_a_store_location(client):
    class AreaOnly(FakeGeocoder):
        def search(self, query, near=None, radius_deg=0.03):
            return [Place(-8.10, 112.68, "Malang, Jawa Timur", "boundary", "administrative")]

    db = SessionLocal()
    try:
        assert ls.locate(db, AreaOnly(), None, "Jl. Tidak Ada No 1, Kabupaten Malang") is None
    finally:
        db.close()
