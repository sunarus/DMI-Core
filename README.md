# DMI Core AI

Pondasi bersama (shared core) untuk bot Telegram dan mini-app DMI — ditulis
dalam Python (stdlib + `requests` saja) agar mudah dipakai ulang oleh semua
bot. Bot pertama yang memakainya: [nft-mint-alert-bot](https://github.com/sunarus/nft-mint-alert-bot).

> **English summary:** a tiny Python toolkit shared by DMI's Telegram bots
> and mini-apps: env config, a Telegram client, atomic JSON state, read-only
> wallet helpers, and scheduling helpers. Alerts only — it never mints, signs,
> claims, or moves funds.

## Isi paket `dmi_core`

| Modul | Fungsi |
| --- | --- |
| `config.py` | Muat konfigurasi dari environment + file `.env` (parser stdlib, tanpa dependensi). Error jelas bila variabel wajib hilang. |
| `telegram.py` | Klien kecil Telegram Bot API: `send_message` dengan retry, timeout, dan mode dry-run. Termasuk helper escape MarkdownV2. |
| `state.py` | Penyimpanan state JSON atomik (tulis file sementara + `os.replace`) + dedup alert (`has_alerted` / `mark_alerted`). |
| `wallets.py` | Helper wallet **read-only**: validasi/normalisasi alamat EVM dan cek klaim airdrop lewat Northline Unclaimed API (gratis, tanpa key). |
| `scheduler.py` | Helper waktu mint (WITA, UTC+8): `parse_time`, `opens_within`, dan `run_interval`. |
| `__main__.py` | Perintah `python -m dmi_core doctor` — periksa konfigurasi dan cek klaim wallet. |

## Instalasi

```bash
pip install -r requirements.txt
cp .env.example .env   # lalu isi token & chat id kamu
```

## Quickstart

```python
from dmi_core import TelegramClient, StateStore, check_claims, load_config

cfg = load_config()            # baca environment + .env
cfg.require_telegram()         # error jelas bila token/chat id belum ada

tg = TelegramClient(cfg.bot_token, cfg.chat_id)
state = StateStore(cfg.state_path)

if not state.seen("mint:mopes"):
    tg.send_message("🎉 Free mint baru: Mopes, buka malam ini 20:00 WITA!")
    state.mark_alerted("mint:mopes")
    state.save()

print(check_claims("0xbb7ae3f19aafe374eecedec0d65611d445921826"))
```

## Doctor check

Periksa konfigurasi dan cek klaim wallet tanpa butuh token Telegram:

```bash
WATCH_WALLETS=0xbb7a...1826,0xdfae...0d5e python -m dmi_core doctor
```

Contoh keluaran:

```
DMI Core AI v0.1.0 — doctor check
Konfigurasi:
  TELEGRAM_BOT_TOKEN: KOSONG
  TELEGRAM_CHAT_ID: KOSONG
  WATCH_WALLETS: 2 wallet
  ...
  0xbb7a...: openClaims=0, approxTotalUsd=0.0, sourcesChecked=14
Doctor selesai: semua OK.
```

Nilai rahasia (token) tidak pernah dicetak.

## Tes

```bash
python3 -m unittest discover -s tests -v
```

## Yang TIDAK dilakukan paket ini

- ❌ Tidak pernah mint NFT untuk kamu.
- ❌ Tidak pernah menandatangani transaksi, mengklaim token, atau menggerakkan dana.
- ❌ Tidak pernah meminta seed phrase / private key — jangan pernah memberikannya ke bot mana pun.
- ❌ Tidak menyimpan token di dalam kode — semua rahasia lewat environment / `.env` (yang di-`.gitignore`).

## Pemilik / Owner

Dibuat oleh pemilik wallet publik `0xbb7ae3f19aafe374eecedec0d65611d445921826` (wallet mint NFT, profil OpenSea `defisniper`). Wallet ini dipakai sebagai default `WATCH_WALLETS` di `.env.example`.

## Lisensi

MIT — lihat `LICENSE`.
