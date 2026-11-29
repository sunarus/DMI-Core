"""DMI Core AI — pondasi bersama untuk bot Telegram dan mini-app DMI.

Paket kecil berbahasa Python (stdlib + requests) yang dipakai ulang oleh
semua bot DMI: konfigurasi dari environment, klien Telegram, penyimpanan
state JSON atomik, helper wallet read-only, dan penjadwal cek berkala.

Yang TIDAK pernah dilakukan paket ini:
- tidak pernah mint NFT, menandatangani transaksi, mengklaim token,
  atau menggerakkan dana;
- tidak pernah meminta atau menyimpan seed phrase / private key.
Semua helper wallet di sini bersifat read-only (hanya membaca data publik).
"""

from dmi_core.config import Config, ConfigError, load_config
from dmi_core.scheduler import opens_within, parse_time
from dmi_core.state import StateStore
from dmi_core.telegram import TelegramClient, escape_markdown
from dmi_core.wallets import (
    check_claims,
    is_valid_evm_address,
    normalize_evm_address,
)

__version__ = "0.1.0"

__all__ = [
    "Config",
    "ConfigError",
    "TelegramClient",
    "StateStore",
    "check_claims",
    "escape_markdown",
    "is_valid_evm_address",
    "load_config",
    "normalize_evm_address",
    "opens_within",
    "parse_time",
    "__version__",
]
