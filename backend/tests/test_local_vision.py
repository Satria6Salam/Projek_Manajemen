"""Bagian model vision lokal yang bisa diuji tanpa server model."""
from app.integrations.vision.local_extractor import INSTRUCTION, LOCAL_SCHEMA, _iso_date


def test_iso_date_formats():
    assert _iso_date("2025-10-05") == "2025-10-05"
    assert _iso_date("05-10-2025") == "2025-10-05"
    assert _iso_date("5/10/25") == "2025-10-05"
    assert _iso_date("01 Oktober 2026") == "2026-10-01"
    assert _iso_date("19 Agu 2026") == "2026-08-19"
    assert _iso_date("3-Dec-2025") == "2025-12-03"
    assert _iso_date("45-10-2025") is None
    assert _iso_date(None) is None


def test_local_schema_is_lean_and_integer():
    props = LOCAL_SCHEMA["properties"]
    assert "transcription" not in props and "unreadable_fields" not in props
    assert "transcription" not in LOCAL_SCHEMA["required"]
    assert props["total"]["type"] == ["integer", "null"]
    assert props["items"]["items"]["properties"]["line_total"]["type"] == ["integer", "null"]
    assert "transcription" not in INSTRUCTION
    assert "bilangan bulat" in INSTRUCTION
