"""Mencari lokasi toko di peta dari data struk.

Sumber, dari yang paling tepat:
1. GPS HP saat struk difoto DI TOKO (difoto langsung dengan kamera, waktu transaksi dekat
   dengan waktu foto, dan tidak bertentangan dengan alamat pada struk) -> "gps".
2. Cabang toko itu di OpenStreetMap yang paling dekat dengan alamat struk / GPS -> "nama_toko".
3. Alamat pada struk yang dicari di OpenStreetMap -> "alamat".

Bila struk tidak memuat alamat, alamat diisi dari peta (reverse geocoding).
Dijalankan di latar belakang setelah struk disimpan, sehingga menyimpan tetap cepat.
"""
from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.timeutils import local_now
from app.integrations.geo.nominatim import Place
from app.models import GeocodeCache, Receipt

logger = logging.getLogger("strukku")

# GPS dipercaya bila waktu transaksi pada struk tidak lebih dari ini dari waktu foto.
GPS_MAX_AGE = timedelta(hours=6)
GPS_MAX_ACCURACY_M = 150
# Alamat struk dan GPS dianggap sepakat bila berjarak <= ini.
AGREE_KM = 2.5
BRANCH_MAX_KM = 1.0

_NOISE = [
    re.compile(r"\b\d{2}\.\d{2}\.\d{2}\s*-\s*\d{2}:\d{2}.*$"),  # tanggal/kode kasir ikut terbaca
    re.compile(r"\b(telp|tlp|telepon|phone|hp|wa|fax|npwp)\b.*$", re.I),
    re.compile(r"\b(rt|rw)\.?\s*\d+(\s*/\s*(rw\.?\s*)?\d+)?", re.I),
]
_NUMBER = re.compile(r"\b(no|nomor)\.?\s*[\w/-]+", re.I)
_UNIT = re.compile(r"\b(blok|ruko|kav|kavling|lt|lantai|unit)\.?\s*[\w/-]+", re.I)


@dataclass
class Location:
    lat: float
    lon: float
    source: str
    address: str | None = None


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def address_queries(address: str) -> list[str]:
    """Variasi pencarian alamat, dari paling rinci ke paling umum."""
    base = " ".join(address.replace("\n", ", ").split())
    for pattern in _NOISE:
        base = pattern.sub("", base)
    base = re.sub(r"\bj[l1i]n?\.?\s", "Jalan ", base, flags=re.I)
    base = re.sub(r"\s*,\s*(,\s*)*", ", ", base).strip(" ,.-")
    out = [base]
    simpler = _UNIT.sub("", _NUMBER.sub("", base))
    simpler = re.sub(r"\s*,\s*(,\s*)*", ", ", simpler).strip(" ,.-")
    if simpler and simpler != base:
        out.append(simpler)
    seen, result = set(), []
    for q in out:
        key = q.lower()
        if len(q) >= 6 and key not in seen:
            seen.add(key)
            result.append(q)
    return result


# Hasil berupa wilayah (titik tengah kabupaten/kecamatan/desa) bukan lokasi toko.
_AREA_KINDS = {"state", "region", "county", "city", "town", "municipality", "district",
               "city_district", "suburb", "village", "postcode"}


def _is_area(place: Place) -> bool:
    return place.category == "boundary" or (place.category == "place" and place.kind in _AREA_KINDS)


def _cached_search(db: Session, geocoder, query: str, near: tuple[float, float] | None = None,
                   radius_deg: float = 0.03) -> list[Place]:
    key = query.lower()
    if near is not None:
        key += f"|{near[0]:.2f},{near[1]:.2f},{radius_deg}"
    key = key[:400]
    row = db.get(GeocodeCache, key)
    if row is not None:
        return [] if row.lat is None else [Place(row.lat, row.lon, row.display_name or "")]
    places = [p for p in geocoder.search(query, near=near, radius_deg=radius_deg) if not _is_area(p)]
    best = places[0] if places else None
    if near is not None and places:
        best = min(places, key=lambda p: haversine_km(near, (p.lat, p.lon)))
    db.merge(GeocodeCache(query=key, lat=best.lat if best else None, lon=best.lon if best else None,
                          display_name=best.display_name[:500] if best else None))
    db.commit()
    return [best] if best else []


def _short_address(display_name: str) -> str:
    """'Indomaret, 50, Jalan Gajayana, Dinoyo, Lowokwaru, Malang, Jawa Timur, 65144, Indonesia'
    -> 'Jalan Gajayana 50, Dinoyo, Lowokwaru, Malang'."""
    parts = [p.strip() for p in display_name.split(",") if p.strip()]
    parts = [p for p in parts if p.lower() != "indonesia" and not re.fullmatch(r"\d{5}", p)]
    if parts and re.fullmatch(r"\d+[a-zA-Z]?", parts[0]) is None and len(parts) > 1 \
            and not re.search(r"\b(jalan|jl|gang|gg)\b", parts[0], re.I):
        parts = parts[1:]  # nama tempat, sudah ada di nama toko
    if len(parts) >= 2 and re.fullmatch(r"\d+[a-zA-Z]?", parts[0]):
        parts = [f"{parts[1]} {parts[0]}"] + parts[2:]
    return ", ".join(parts[:4])[:300]


def locate(db: Session, geocoder, merchant: str | None, address: str | None,
           device: tuple[float, float] | None = None, device_accuracy: float | None = None,
           transaction_date: datetime | None = None, now: datetime | None = None) -> Location | None:
    now = now or local_now()
    address = (address or "").strip()
    merchant = (merchant or "").strip()

    addr_place: Place | None = None
    for query in address_queries(address) if address else []:
        # Dekat GPS dulu (alamat pendek seperti "Jl. Merdeka" ada di banyak kota).
        found = _cached_search(db, geocoder, query, near=device, radius_deg=0.25) if device else []
        found = found or _cached_search(db, geocoder, query)
        if found:
            addr_place = found[0]
            break

    gps_ok = device is not None and (device_accuracy is None or device_accuracy <= GPS_MAX_ACCURACY_M)
    if gps_ok and transaction_date is not None and abs(now - transaction_date) > GPS_MAX_AGE:
        gps_ok = False  # struk lama yang difoto belakangan: HP tidak sedang di toko
    if gps_ok and addr_place is not None and haversine_km(device, (addr_place.lat, addr_place.lon)) > AGREE_KM:
        gps_ok = False  # alamat struk menunjuk tempat lain

    reference = device if gps_ok else ((addr_place.lat, addr_place.lon) if addr_place else None)
    branch: Place | None = None
    if merchant and reference is not None:
        found = _cached_search(db, geocoder, merchant, near=reference, radius_deg=0.02)
        if found and haversine_km(reference, (found[0].lat, found[0].lon)) <= BRANCH_MAX_KM:
            branch = found[0]

    if gps_ok:
        # Cabang di peta yang sangat dekat dengan GPS: titiknya lebih tepat (GPS di dalam gedung meleset).
        if branch is not None and haversine_km(device, (branch.lat, branch.lon)) <= 0.15:
            loc = Location(branch.lat, branch.lon, "gps")
        else:
            loc = Location(device[0], device[1], "gps")
    elif branch is not None:
        loc = Location(branch.lat, branch.lon, "nama_toko")
    elif addr_place is not None:
        loc = Location(addr_place.lat, addr_place.lon, "alamat")
    else:
        return None

    if not address:
        place = geocoder.reverse(loc.lat, loc.lon)
        if place is not None and place.display_name:
            loc.address = _short_address(place.display_name)
    return loc


def locate_receipt(receipt_id: int, device: tuple[float, float] | None = None,
                   device_accuracy: float | None = None) -> None:
    """Tugas latar belakang: cari lokasi lalu simpan ke struk."""
    from app.db.session import SessionLocal
    from app.integrations.providers import get_geocoder

    geocoder = get_geocoder()
    if geocoder is None:
        return
    db = SessionLocal()
    try:
        receipt = db.get(Receipt, receipt_id)
        if receipt is None or not (receipt.merchant_name or receipt.merchant_address or device):
            return
        loc = locate(db, geocoder, receipt.merchant_name, receipt.merchant_address, device,
                     device_accuracy, receipt.transaction_date)
        if loc is None:
            return
        receipt.merchant_lat, receipt.merchant_lon, receipt.location_source = loc.lat, loc.lon, loc.source
        if loc.address and not receipt.merchant_address:
            receipt.merchant_address = loc.address
        db.commit()
    except Exception:  # pragma: no cover - lokasi tidak boleh mengganggu apa pun
        logger.exception("Gagal mencari lokasi toko untuk struk %s", receipt_id)
    finally:
        db.close()
