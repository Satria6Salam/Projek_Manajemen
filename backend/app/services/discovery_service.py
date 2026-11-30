"""Penemuan server otomatis di jaringan lokal (LAN / Wi-Fi / hotspot).

HP mengirim paket UDP broadcast `STRUKKU_DISCOVER` ke port DISCOVERY_PORT. Server ini
menjawab langsung ke HP dengan JSON berisi port HTTP, sehingga HP tahu alamat server
tanpa perlu mengetik IP lagi setiap kali laptop pindah Wi-Fi (IP-nya berubah).

Hanya aktif bila LAN_DISCOVERY=true (bawaan: aktif di development, mati di production).
"""
from __future__ import annotations

import json
import logging
import socket
import threading

from app.core.config import settings

logger = logging.getLogger("strukku")

MAGIC = b"STRUKKU_DISCOVER"


class DiscoveryResponder:
    def __init__(self, port: int, http_port: int):
        self.port = port
        self.http_port = http_port
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def reply_payload(self) -> bytes:
        return json.dumps({
            "app": "strukku",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "port": self.http_port,
            "api_prefix": settings.API_PREFIX,
        }).encode()

    def start(self) -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", self.port))
            sock.settimeout(1.0)
        except OSError as exc:
            logger.warning("Penemuan server (UDP %s) tidak aktif: %s", self.port, exc)
            return False
        self._sock = sock
        self._thread = threading.Thread(target=self._loop, name="strukku-discovery", daemon=True)
        self._thread.start()
        logger.info("Penemuan server aktif di UDP %s (HP menemukan server otomatis).", self.port)
        return True

    def _loop(self) -> None:
        assert self._sock is not None
        payload = self.reply_payload()
        while not self._stop.is_set():
            try:
                data, addr = self._sock.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            if data.strip().startswith(MAGIC):
                try:
                    self._sock.sendto(payload, addr)
                except OSError:
                    pass

    def stop(self) -> None:
        self._stop.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass


def start_discovery() -> DiscoveryResponder | None:
    if not settings.lan_discovery_enabled:
        return None
    responder = DiscoveryResponder(settings.DISCOVERY_PORT, settings.HTTP_PORT)
    return responder if responder.start() else None
