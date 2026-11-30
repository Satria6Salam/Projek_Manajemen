"""Pencarian alamat <-> koordinat memakai OpenStreetMap Nominatim (gratis, tanpa API key).

Yang dikirim hanya data TOKO (alamat / nama toko dari struk, atau koordinat toko),
tidak pernah data pengguna. Kebijakan Nominatim: maks. 1 permintaan per detik dan
User-Agent yang jelas; hasil disimpan di cache database oleh location_service.
GEOCODER_URL bisa diarahkan ke server Nominatim sendiri.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass

import httpx

logger = logging.getLogger("strukku")


@dataclass(frozen=True)
class Place:
    lat: float
    lon: float
    display_name: str
    # Jenis tempat menurut OSM (mis. "shop", "amenity", "highway", "place").
    category: str = ""
    kind: str = ""


class NominatimGeocoder:
    name = "nominatim"

    def __init__(self, base_url: str, user_agent: str, timeout: float = 5.0, min_interval: float = 1.1):
        self.base_url = base_url.rstrip("/")
        self.headers = {"User-Agent": user_agent, "Accept-Language": "id"}
        self.timeout = timeout
        self.min_interval = min_interval
        self._lock = threading.Lock()
        self._last = 0.0

    def _get(self, path: str, params: dict) -> list | dict | None:
        with self._lock:
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            try:
                res = httpx.get(f"{self.base_url}{path}", params={**params, "format": "jsonv2"},
                                headers=self.headers, timeout=self.timeout)
                res.raise_for_status()
                return res.json()
            except Exception as exc:
                logger.warning("Geocoder gagal (%s): %s", path, exc)
                return None
            finally:
                self._last = time.monotonic()

    @staticmethod
    def _place(row: dict) -> Place | None:
        try:
            return Place(float(row["lat"]), float(row["lon"]), row.get("display_name", ""),
                         row.get("category", ""), row.get("type", ""))
        except (KeyError, TypeError, ValueError):
            return None

    def search(self, query: str, near: tuple[float, float] | None = None, radius_deg: float = 0.03) -> list[Place]:
        params = {"q": query, "countrycodes": "id", "limit": 5}
        if near is not None:
            lat, lon = near
            params.update(viewbox=f"{lon - radius_deg},{lat + radius_deg},{lon + radius_deg},{lat - radius_deg}",
                          bounded=1)
        data = self._get("/search", params)
        return [p for p in (self._place(r) for r in data or []) if p is not None] if isinstance(data, list) else []

    def reverse(self, lat: float, lon: float) -> Place | None:
        data = self._get("/reverse", {"lat": lat, "lon": lon, "zoom": 18, "addressdetails": 1})
        if not isinstance(data, dict) or "lat" not in data:
            return None
        return self._place(data)
