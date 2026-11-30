import json
import socket

from app.services.discovery_service import DiscoveryResponder


def test_discovery_replies_with_http_port():
    responder = DiscoveryResponder(0, 8123)
    # Port 0 = pilih port bebas (hindari bentrok dengan server yang sedang jalan).
    responder.port = 0
    assert responder.start()
    port = responder._sock.getsockname()[1]
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client.settimeout(3)
        client.sendto(b"STRUKKU_DISCOVER", ("127.0.0.1", port))
        data = json.loads(client.recvfrom(512)[0])
        assert data["app"] == "strukku" and data["port"] == 8123
        # Paket lain diabaikan.
        client.sendto(b"HELLO", ("127.0.0.1", port))
        client.settimeout(0.5)
        try:
            client.recvfrom(512)
            raise AssertionError("seharusnya tidak dijawab")
        except socket.timeout:
            pass
    finally:
        responder.stop()
