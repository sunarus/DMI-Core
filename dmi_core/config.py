"""Konfigurasi berbasis environment untuk bot-bot DMI.

Membaca variabel dari environment dan (opsional) dari file ``.env`` dengan
parser kecil berbasis stdlib — tanpa dependensi tambahan.

Variabel yang dikenal:

- ``TELEGRAM_BOT_TOKEN``  — token bot dari @BotFather (rahasia).
- ``TELEGRAM_CHAT_ID``    — id chat tujuan alert Telegram.
- ``WATCH_WALLETS``       — daftar alamat wallet EVM, dipisah koma.
- ``STATE_PATH``           — lokasi file state JSON (default: ``state.json``).
- ``DRY_RUN``              — ``1``/``true``/``yes`` berarti mode kering:
  pesan Telegram hanya dicetak, tidak dikirim.

Nilai rahasia (token) tidak pernah dicetak atau ditulis ke log oleh modul ini.
"""

from __future__ import annotations

import os
from pathlib import Path

# Variabel yang wajib ada agar bot bisa mengirim alert Telegram.
REQUIRED_TELEGRAM_VARS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")

# Semua variabel yang dikenal, beserta nilai defaultnya (None = tanpa default).
KNOWN_VARS = {
    "TELEGRAM_BOT_TOKEN": None,
    "TELEGRAM_CHAT_ID": None,
    "WATCH_WALLETS": "",
    "STATE_PATH": "state.json",
    "DRY_RUN": "0",
}


class ConfigError(Exception):
    """Konfigurasi tidak lengkap atau tidak valid."""


def parse_dotenv(path: str | Path) -> dict[str, str]:
    """Baca file .env sederhana ke dict (stdlib saja).

    Mendukung baris ``KUNCI=nilai``, nilai ber-quotes (``"..."`` atau
    ``'...'``), komentar ``#`` di awal baris, dan ``export KUNCI=nilai``.
    Nilai yang sudah ada di environment tidak ditimpa oleh file .env.
    """
    values: dict[str, str] = {}
    env_path = Path(path)
    if not env_path.is_file():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and key not in os.environ:
            values[key] = value
    return values


def _as_bool(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "on")


class Config:
    """Konfigurasi bot yang sudah tervalidasi."""

    def __init__(
        self,
        bot_token: str | None = None,
        chat_id: str | None = None,
        wallets: list[str] | None = None,
        state_path: str = "state.json",
        dry_run: bool = False,
    ) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.wallets = list(wallets or [])
        self.state_path = state_path
        self.dry_run = dry_run

    @property
    def telegram_ready(self) -> bool:
        """True bila token dan chat id Telegram sudah terisi."""
        return bool(self.bot_token and self.chat_id)

    def require_telegram(self) -> None:
        """Lempar ConfigError bila variabel Telegram belum lengkap."""
        values = {
            "TELEGRAM_BOT_TOKEN": self.bot_token,
            "TELEGRAM_CHAT_ID": self.chat_id,
        }
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise ConfigError(
                "Variabel Telegram belum lengkap, yang hilang: "
                + ", ".join(missing)
                + ". Isi lewat environment atau file .env."
            )

    def describe(self) -> dict[str, str]:
        """Status konfigurasi tanpa menampilkan nilai rahasia."""
        return {
            "TELEGRAM_BOT_TOKEN": "terisi" if self.bot_token else "KOSONG",
            "TELEGRAM_CHAT_ID": "terisi" if self.chat_id else "KOSONG",
            "WATCH_WALLETS": f"{len(self.wallets)} wallet",
            "STATE_PATH": self.state_path,
            "DRY_RUN": "ya" if self.dry_run else "tidak",
        }


def load_config(dotenv_path: str | Path | None = ".env") -> Config:
    """Muat konfigurasi dari environment (+ file .env bila ada).

    File .env hanya mengisi variabel yang belum ada di environment.
    Tidak ada variabel wajib di sini — gunakan ``require_telegram()``
    bila bot memang butuh mengirim pesan Telegram.
    """
    if dotenv_path is not None:
        for key, value in parse_dotenv(dotenv_path).items():
            os.environ.setdefault(key, value)

    wallets_raw = os.environ.get("WATCH_WALLETS", KNOWN_VARS["WATCH_WALLETS"] or "")
    wallets = [w.strip() for w in wallets_raw.split(",") if w.strip()]
    return Config(
        bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
        chat_id=os.environ.get("TELEGRAM_CHAT_ID"),
        wallets=wallets,
        state_path=os.environ.get("STATE_PATH", KNOWN_VARS["STATE_PATH"] or "state.json"),
        dry_run=_as_bool(os.environ.get("DRY_RUN", KNOWN_VARS["DRY_RUN"] or "0")),
    )
