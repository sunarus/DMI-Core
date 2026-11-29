"""Klien kecil untuk Telegram Bot API (hanya kirim pesan).

Tidak ada polling atau webhook di sini — modul ini hanya mengirim pesan
lewat ``sendMessage``. Token tidak pernah dicetak ke log.

Mode kering (``dry_run=True``): pesan hanya dicetak ke stdout, tidak ada
permintaan HTTP yang dikirim. Berguna untuk tes tanpa token.
"""

from __future__ import annotations

import time

import requests

API_BASE = "https://api.telegram.org"

# Karakter yang harus di-escape pada MarkdownV2 Telegram.
_MARKDOWN_V2_SPECIALS = set(r"_*[]()~`>#+-=|{}.!")


def escape_markdown(text: str) -> str:
    """Escape teks agar aman dipakai sebagai pesan MarkdownV2.

    Setiap karakter khusus MarkdownV2 diawali backslash. Teks biasa
    (huruf, angka, spasi, tanda baca umum seperti koma dan titik dua)
    tidak diubah.
    """
    return "".join(
        ("\\" + ch if ch in _MARKDOWN_V2_SPECIALS else ch) for ch in text
    )


class TelegramError(Exception):
    """Telegram Bot API mengembalikan error."""


class TelegramClient:
    """Klien minimal untuk mengirim pesan Telegram."""

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        *,
        dry_run: bool = False,
        timeout: int = 15,
        max_retries: int = 3,
    ) -> None:
        if not bot_token:
            raise ValueError("bot_token wajib diisi")
        if not chat_id:
            raise ValueError("chat_id wajib diisi")
        self.bot_token = bot_token
        self.chat_id = str(chat_id)
        self.dry_run = dry_run
        self.timeout = timeout
        self.max_retries = max_retries

    def send_message(
        self,
        text: str,
        *,
        parse_mode: str | None = None,
        disable_preview: bool = True,
    ) -> dict:
        """Kirim satu pesan teks ke chat yang dikonfigurasi.

        Mengulang otomatis (dengan jeda) bila gagal karena masalah
        jaringan atau Telegram menjawab 429/5xx. Mode kering hanya
        mencetak pesan dan mengembalikan dict penanda.
        """
        if self.dry_run:
            print(f"[dry-run] Telegram -> chat {self.chat_id}:")
            print(text)
            return {"ok": True, "dry_run": True, "chat_id": self.chat_id}

        payload: dict[str, object] = {
            "chat_id": self.chat_id,
            "text": text,
            "disable_web_page_preview": disable_preview,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        url = f"{API_BASE}/bot{self.bot_token}/sendMessage"
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(url, json=payload, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(2 ** attempt)
                continue
            if response.status_code == 200:
                return response.json()
            if response.status_code in (429, 500, 502, 503, 504):
                last_error = TelegramError(
                    f"Telegram HTTP {response.status_code}: {response.text[:200]}"
                )
                time.sleep(2 ** attempt)
                continue
            raise TelegramError(
                f"Telegram HTTP {response.status_code}: {response.text[:200]}"
            )
        raise TelegramError(f"Gagal mengirim pesan setelah {self.max_retries} percobaan: {last_error}")
