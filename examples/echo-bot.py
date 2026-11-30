"""Contoh bot DMI — /start, echo, dan /webapp.

Menunjukkan cara memakai paket dmi_core dalam satu bot utuh:
``load_config`` (environment + .env), ``TelegramClient``,
``StateStore`` (dedup), dan ``validate_init_data`` untuk Mini App.

Perintah yang dikenal:
- ``/start`` — sapaan.
- teks apa pun — di-echo kembali (sekali saja per message_id).
- ``/webapp <initData>`` — contoh validasi initData Mini App: bot
  memeriksa tanda tangan dan umur data, lalu membalas siapa user-nya.
  Di Mini App sungguhan, frontend mengirim ``Telegram.WebApp.initData``
  ke server; di sini ditempel manual untuk demo.

Jalankan dari root repo:
    cp .env.example .env   # isi TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
    pip install -r requirements.txt
    python examples/echo-bot.py

File ini tidak menjalankan apa pun saat di-import — bot hanya jalan
bila dieksekusi langsung (``if __name__ == "__main__"``).
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests

from dmi_core import (
    StateStore,
    TelegramClient,
    WebAppValidationError,
    load_config,
    validate_init_data,
)

API_BASE = "https://api.telegram.org"


def handle_webapp(text: str, client: TelegramClient, bot_token: str) -> None:
    """Tangani /webapp: jelaskan, atau validasi initData bila ditempel."""
    parts = text.split(None, 1)
    if len(parts) < 2:
        client.send_message(
            "Perintah /webapp butuh initData Mini App.\n"
            "Di Mini App sungguhan, frontend mengirim "
            "Telegram.WebApp.initData ke server, lalu server memanggil "
            "validate_init_data(init_data, bot_token) untuk memastikan "
            "datanya asli dari Telegram.\n"
            "Coba: /webapp <initData>"
        )
        return
    init_data = parts[1].strip()
    try:
        data = validate_init_data(init_data, bot_token)
    except WebAppValidationError as exc:
        client.send_message(f"initData TIDAK VALID: {exc}")
        return
    user = data.get("user", {})
    name = user.get("first_name", "?") if isinstance(user, dict) else "?"
    user_id = user.get("id", "?") if isinstance(user, dict) else "?"
    client.send_message(
        f"initData VALID ✅\nUser: {name} (id {user_id})\n"
        f"auth_date: {data.get('auth_date')}"
    )


def handle_update(update: dict, client: TelegramClient, state: StateStore, bot_token: str) -> None:
    """Tangani satu update getUpdates: /start, /webapp, atau echo."""
    message = update.get("message") or {}
    chat_id = str(message.get("chat", {}).get("id", ""))
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return
    if text.startswith("/start"):
        client.send_message(
            "Halo! Saya contoh bot DMI.\n"
            "Kirim pesan apa saja (saya echo), atau coba /webapp <initData>."
        )
        return
    if text.startswith("/webapp"):
        handle_webapp(text, client, bot_token)
        return
    key = f"echo:{message.get('message_id')}"
    if state.seen(key):
        return
    client.send_message(f"Echo: {text}")
    state.mark_alerted(key)
    state.save()


def main() -> None:
    cfg = load_config()
    cfg.require_telegram()
    client = TelegramClient(cfg.bot_token, cfg.chat_id, dry_run=cfg.dry_run)
    state = StateStore(cfg.state_path)
    offset = None
    print("Contoh bot DMI jalan (polling getUpdates). Ctrl+C untuk berhenti.")
    while True:
        params = {"timeout": 30}
        if offset is not None:
            params["offset"] = offset
        resp = requests.get(
            f"{API_BASE}/bot{cfg.bot_token}/getUpdates",
            params=params,
            timeout=35,
        )
        data = resp.json()
        for update in data.get("result", []):
            offset = update["update_id"] + 1
            handle_update(update, client, state, cfg.bot_token)
        time.sleep(1)


if __name__ == "__main__":
    main()
