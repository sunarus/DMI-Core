"""Perintah ``python -m dmi_core`` — demo, doctor check & scaffold bot.

Penggunaan:
    python -m dmi_core doctor     periksa konfigurasi + cek klaim wallet
    python -m dmi_core init NAMA  buat kerangka bot baru di ./NAMA
    python -m dmi_core --help     bantuan

Perintah ``doctor``:
- menampilkan status konfigurasi (hanya "terisi"/"KOSONG", nilai rahasia
  seperti token TIDAK PERNAH dicetak),
- memvalidasi alamat wallet yang dikonfigurasi,
- melakukan cek klaim read-only untuk tiap wallet dan mencetak
  jumlah openClaims.

Doctor sengaja TIDAK membutuhkan token Telegram — ia tetap jalan walau
token belum diisi.

Perintah ``init``:
- menulis ``main.py`` (bot /start + echo memakai polling getUpdates),
  ``.env.example``, ``.gitignore``, dan ``README.md`` ke direktori baru;
- menolak menimpa file yang sudah ada, kecuali diberi ``--force``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from dmi_core import __version__
from dmi_core.config import ConfigError, load_config
from dmi_core.wallets import check_claims, is_valid_evm_address

USAGE = """DMI Core AI v{version}

Penggunaan:
  python -m dmi_core doctor          periksa konfigurasi + cek klaim wallet
  python -m dmi_core init NAMA       buat kerangka bot baru di ./NAMA
  python -m dmi_core init NAMA --dir DIR [--force]
  python -m dmi_core --help          tampilkan bantuan ini
"""

# Nama bot hanya boleh huruf, angka, '-' dan '_' (aman jadi nama direktori).
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")

# File yang ditulis `dmi init` ke direktori baru.
INIT_FILES = ("main.py", ".env.example", ".gitignore", "README.md")

# Template main.py scaffold — string biasa (tanpa .format), karena isinya
# mengandung kurung kurawal (dict literal, f-string) dan docstring.
_SCAFFOLD_MAIN = '''"""Bot contoh DMI — /start + echo, polling getUpdates.

Jalankan:
    cp .env.example .env   # isi TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
    pip install -r requirements.txt
    python main.py
"""

import time

import requests

from dmi_core import StateStore, TelegramClient, load_config

API_BASE = "https://api.telegram.org"


def handle_update(update, client, state):
    """Tangani satu update: /start dibalas sapaan, teks lain di-echo."""
    message = update.get("message") or {}
    chat_id = str(message.get("chat", {}).get("id", ""))
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return
    if text.startswith("/start"):
        client.send_message(
            "Halo! Saya bot contoh DMI. Kirim pesan apa saja, saya balas."
        )
        return
    key = f"echo:{message.get('message_id')}"
    if state.seen(key):
        return
    client.send_message(f"Echo: {text}")
    state.mark_alerted(key)
    state.save()


def main():
    cfg = load_config()
    cfg.require_telegram()
    client = TelegramClient(cfg.bot_token, cfg.chat_id, dry_run=cfg.dry_run)
    state = StateStore(cfg.state_path)
    offset = None
    print("Bot jalan (polling getUpdates). Ctrl+C untuk berhenti.")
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
            handle_update(update, client, state)
        time.sleep(1)


if __name__ == "__main__":
    main()
'''

_SCAFFOLD_ENV_EXAMPLE = """# Salin ke .env lalu isi nilai aslimu. JANGAN commit file .env!
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
WATCH_WALLETS=
STATE_PATH=state.json
DRY_RUN=0
"""

_SCAFFOLD_GITIGNORE = """.env
state.json
__pycache__/
*.pyc
"""


def _scaffold_readme(name: str) -> str:
    return f"""# {name}

Bot Telegram contoh, dibuat dengan `python -m dmi_core init {name}`.
Memakai paket `dmi_core` (config, TelegramClient, StateStore).

## Menjalankan

```bash
cp .env.example .env   # isi TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
pip install -r requirements.txt
python main.py
```

Perintah yang dikenal bot: `/start` (sapaan) dan teks apa pun (di-echo).
Pesan yang sudah dibalas tidak dikirim dua kali (dedup via StateStore).
"""


def cmd_doctor() -> int:
    """Jalankan doctor check, kembalikan 0 bila semua OK, 1 bila ada masalah."""
    print(f"DMI Core AI v{__version__} — doctor check")
    print("=" * 44)
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"Konfigurasi bermasalah: {exc}")
        return 1

    print("Konfigurasi:")
    for key, value in config.describe().items():
        print(f"  {key}: {value}")
    print()

    if not config.wallets:
        print("Tidak ada wallet yang dikonfigurasi (isi WATCH_WALLETS).")
        return 1

    problems = 0
    for address in config.wallets:
        if not is_valid_evm_address(address):
            print(f"  {address}: ALAMAT TIDAK VALID")
            problems += 1
            continue
        try:
            result = check_claims(address)
        except Exception as exc:  # noqa: BLE001 - laporkan apa pun yang gagal
            print(f"  {address}: cek klaim gagal ({exc})")
            problems += 1
            continue
        open_claims = result.get("openClaims", "?")
        total_usd = result.get("approxTotalUsd", "?")
        checked = result.get("sourcesChecked", "?")
        print(
            f"  {address}: openClaims={open_claims}, "
            f"approxTotalUsd={total_usd}, sourcesChecked={checked}"
        )

    print()
    if problems:
        print(f"Doctor selesai dengan {problems} masalah.")
        return 1
    print("Doctor selesai: semua OK.")
    return 0


def cmd_init(args: list[str]) -> int:
    """Buat kerangka bot baru. Kembalikan 0 bila berhasil, 1 bila gagal.

    Penggunaan: ``init NAMA [--dir DIR] [--force]``
    """
    name = None
    target_dir: str | None = None
    force = False
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--force":
            force = True
        elif arg == "--dir":
            if i + 1 >= len(args):
                print("init: --dir butuh nilai direktori.")
                return 1
            i += 1
            target_dir = args[i]
        elif arg.startswith("--"):
            print(f"init: opsi tidak dikenal: {arg!r}")
            return 1
        elif name is None:
            name = arg
        else:
            print(f"init: argumen berlebih: {arg!r}")
            return 1
        i += 1

    if name is None:
        print("init: nama bot wajib diisi. Contoh: python -m dmi_core init bot-saya")
        return 1
    if not _NAME_RE.match(name):
        print(
            f"init: nama bot tidak valid: {name!r} — hanya boleh huruf, "
            "angka, '-' dan '_', diawali huruf/angka."
        )
        return 1

    target = Path(target_dir) if target_dir else Path.cwd() / name
    contents = {
        "main.py": _SCAFFOLD_MAIN,
        ".env.example": _SCAFFOLD_ENV_EXAMPLE,
        ".gitignore": _SCAFFOLD_GITIGNORE,
        "README.md": _scaffold_readme(name),
    }

    existing = [f for f in INIT_FILES if (target / f).exists()]
    if existing and not force:
        print(
            f"init: {target} sudah berisi {', '.join(existing)} — "
            "menolak menimpa. Pakai --force untuk menimpa."
        )
        return 1

    target.mkdir(parents=True, exist_ok=True)
    for filename, text in contents.items():
        (target / filename).write_text(text, encoding="utf-8")
    print(f"Bot {name} dibuat di {target}:")
    for filename in INIT_FILES:
        print(f"  {filename}")
    print("Lanjut: cp .env.example .env, isi token, lalu python main.py")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print(USAGE.format(version=__version__))
        return 0
    if args[0] == "doctor":
        return cmd_doctor()
    if args[0] == "init":
        return cmd_init(args[1:])
    print(f"Perintah tidak dikenal: {args[0]!r}\n")
    print(USAGE.format(version=__version__))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
