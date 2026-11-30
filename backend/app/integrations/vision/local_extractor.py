"""Membaca struk dengan model vision LOKAL (mis. Qwen3-VL lewat Ollama atau llama.cpp).

Semuanya berjalan di komputer sendiri: gratis dan foto tidak dikirim ke layanan luar.
Berbeda dengan Claude vision (yang menggantikan OCR), hasil model lokal TIDAK langsung
dipercaya: receipt_reader mencocokkannya dengan teks OCR (setiap harga harus benar-benar
tercetak) dan hitungan angka, lalu memakainya bila lebih konsisten daripada OCR.

Server yang didukung:
  - Ollama   : `ollama pull qwen3-vl:2b-instruct`, LOCAL_VISION_URL=http://127.0.0.1:11434/v1
               Dipanggil lewat API asli Ollama (/api/chat) supaya bisa mematikan mode
               "berpikir" dan memperbesar konteks (bawaan endpoint OpenAI-nya 4096 token,
               terlalu kecil untuk foto + struk panjang). Pakai varian `-instruct`: varian
               biasa tetap "berpikir" ribuan token dulu sehingga di CPU butuh >5 menit.
  - llama.cpp: `llama-server -hf Qwen/Qwen3-VL-2B-Instruct-GGUF:Q4_K_M`,
               LOCAL_VISION_URL=http://127.0.0.1:8080/v1 (API kompatibel OpenAI)
Aktif dengan VISION_EXTRACTION=local.
"""
from __future__ import annotations

import copy
import json
import logging
import re

import httpx
from PIL import Image
from pydantic import ValidationError

from app.integrations.parser.base import ParsedReceipt
from app.integrations.vision.claude_extractor import PROMPT, SCHEMA, ReceiptExtraction, encode_image, to_parsed

logger = logging.getLogger("strukku")

# Model kecil di CPU hanya ~5 token/detik, jadi keluarannya dipangkas:
#  - tanpa `transcription` (teks struk sudah ada dari OCR) dan `unreadable_fields`
#    (model kecil mengisinya asal); keduanya menghabiskan lebih dari separuh token.
#  - semua uang wajib bilangan BULAT: tanpa ini model menulis 62.500 (= 62,5).
_DROP = ("transcription", "unreadable_fields")
_MONEY = ("subtotal", "discount", "tax_and_charges", "total", "amount_paid", "change")


def _local_schema() -> dict:
    schema = copy.deepcopy(SCHEMA)
    for key in _DROP:
        schema["properties"].pop(key, None)
    schema["required"] = [k for k in schema["required"] if k not in _DROP]
    for key in _MONEY:
        schema["properties"][key]["type"] = ["integer", "null"]
    item = schema["properties"]["items"]["items"]["properties"]
    for key in ("unit_price", "line_total"):
        item[key]["type"] = ["integer", "null"]
    return schema


LOCAL_SCHEMA = _local_schema()
INSTRUCTION = "\n".join(
    line for line in PROMPT.splitlines()
    if not line.lstrip("- ").startswith(("transcription", "JANGAN MENEBAK", "unreadable_fields"))
) + (
    "\n- JANGAN MENEBAK: nilai yang tidak terbaca diisi null."
    "\n- Semua angka uang ditulis sebagai bilangan bulat rupiah tanpa titik/koma, mis. 62500."
    "\nJawab HANYA dengan JSON sesuai skema."
)
MAX_OUTPUT_TOKENS = 2048
CONTEXT_TOKENS = 8192

_DMY = re.compile(r"^\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\s*$")
_D_MONTH_Y = re.compile(r"^\s*(\d{1,2})[\s\-/.]+([A-Za-z]{3,9})[\s\-/.,]+(\d{2,4})\s*$")
_MONTHS = {
    "jan": 1, "feb": 2, "peb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7,
    "agu": 8, "agt": 8, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "nop": 11,
    "des": 12, "dec": 12,
}


def _iso_date(value: str | None) -> str | None:
    """Model kecil sering menulis tanggal seperti tercetak ("05-10-2025", "01 Oktober 2026"):
    ubah ke YYYY-MM-DD."""
    if not value:
        return value
    if m := _DMY.match(value):
        day, month, year = (int(g) for g in m.groups())
    elif (m := _D_MONTH_Y.match(value)) and m.group(2)[:3].lower() in _MONTHS:
        day, month, year = int(m.group(1)), _MONTHS[m.group(2)[:3].lower()], int(m.group(3))
    else:
        return value
    if year < 100:
        year += 2000
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    return f"{year:04d}-{month:02d}-{day:02d}"


class LocalVisionExtractor:
    """`extract` mengembalikan None bila server model tidak jalan / keluaran tidak valid."""

    label = "Model vision lokal"
    # Hasil dicek silang dengan OCR (bukan pengganti OCR).
    cross_check = True

    def __init__(self, base_url: str, model: str, timeout: float = 90.0, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.api_key = api_key
        self.label = f"Vision lokal ({model})"
        self._ollama: bool | None = None

    def configured(self) -> bool:
        return bool(self.base_url and self.model)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    @property
    def _root(self) -> str:
        return self.base_url.removesuffix("/v1")

    def _is_ollama(self) -> bool:
        """Ollama punya /api/version; llama.cpp dan server OpenAI lain tidak."""
        if self._ollama is None:
            try:
                res = httpx.get(f"{self._root}/api/version", timeout=3)
                self._ollama = res.status_code == 200 and "version" in res.json()
            except Exception:
                return False  # belum terjangkau: cek lagi lain kali
        return self._ollama

    def status(self) -> dict:
        try:
            res = httpx.get(f"{self.base_url}/models", timeout=3, headers=self._headers() or None)
            ready = res.status_code == 200
            message = "OK" if ready else f"HTTP {res.status_code}"
        except Exception as exc:
            ready, message = False, f"server model tidak terjangkau: {exc.__class__.__name__}"
        return {"engine": "local-vision", "model": self.model, "ready": ready, "message": message}

    def _ask_ollama(self, image_b64: str) -> tuple[str, bool]:
        body = {
            "model": self.model,
            "stream": False,
            "think": False,
            "format": LOCAL_SCHEMA,
            "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS, "num_predict": MAX_OUTPUT_TOKENS},
            "messages": [{"role": "user", "content": INSTRUCTION, "images": [image_b64]}],
        }
        res = httpx.post(f"{self._root}/api/chat", json=body, headers=self._headers(), timeout=self.timeout)
        res.raise_for_status()
        data = res.json()
        return data["message"].get("content") or "", data.get("done_reason") == "length"

    def _ask_openai(self, image_b64: str) -> tuple[str, bool]:
        body = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": MAX_OUTPUT_TOKENS,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "receipt", "strict": True, "schema": LOCAL_SCHEMA},
            },
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                    {"type": "text", "text": INSTRUCTION},
                ],
            }],
        }
        res = httpx.post(f"{self.base_url}/chat/completions", json=body, headers=self._headers(), timeout=self.timeout)
        res.raise_for_status()
        choice = res.json()["choices"][0]
        return choice["message"]["content"] or "", choice.get("finish_reason") == "length"

    def extract(self, image: Image.Image) -> tuple[ParsedReceipt, ReceiptExtraction] | None:
        image_b64 = encode_image(image)
        try:
            ask = self._ask_ollama if self._is_ollama() else self._ask_openai
            text, truncated = ask(image_b64)
        except Exception as exc:
            logger.warning("Vision lokal gagal (%s); memakai OCR saja", exc.__class__.__name__)
            return None
        if truncated:
            logger.warning("Vision lokal: keluaran terpotong; memakai OCR saja")
            return None
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`").removeprefix("json").strip()
        try:
            raw = json.loads(text)
            raw.setdefault("transcription", "")
            raw.setdefault("unreadable_fields", [])
            raw["transaction_date"] = _iso_date(raw.get("transaction_date"))
            data = ReceiptExtraction.model_validate(raw)
        except (json.JSONDecodeError, ValidationError, AttributeError):
            logger.warning("Vision lokal: keluaran tidak sesuai skema; memakai OCR saja")
            return None
        return to_parsed(data), data
