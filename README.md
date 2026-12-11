# DMI Core

Pondasi bersama (shared core) untuk bot Telegram, Logistik dan mini-app DMI — ditulis
dalam Python (stdlib + `requests` saja) agar mudah dipakai ulang oleh semua
bot. Bot pertama yang memakainya: [nft-mint-alert-bot](https://github.com/sunarus/nft-mint-alert-bot).

> **English summary:** a tiny Python toolkit shared by DMI's Telegram bots
> and mini-apps: env config, a Telegram client, atomic JSON state, read-only
> wallet helpers (EVM + Solana), Mini App initData validation, a bot
> scaffolder, and scheduling helpers. Alerts only — it never mints, signs,
> claims, or moves funds.

## Semua repositori DMI

DMI-Core adalah repositori utama — semua repositori di bawah ini terhubung ke sini.

### Bot & mini-app Telegram

- [nft-mint-alert-bot](https://github.com/sunarus/nft-mint-alert-bot) — pantau free mint / FCFS NFT + klaim airdrop, memakai `dmi_core`.
- [telegram-mini-apps](https://github.com/sunarus/telegram-mini-apps) — template Telegram Mini App + bot.
- [cat-meme-nft-creator](https://github.com/sunarus/cat-meme-nft-creator) — generator meme kucing + builder koleksi NFT.
- [wallet-key-bot](https://github.com/sunarus/wallet-key-bot) — generator 12 kata wallet Ethereum + simpan alamat (multi-user, pakai izin dulu), memakai `dmi_core`.

### Logistik

- [warehouse-logistics](https://github.com/sunarus/warehouse-logistics) — inventori, lokasi & laporan stok (Python stdlib + SQLite).
- [mining-contractor-logistics](https://github.com/sunarus/mining-contractor-logistics) — armada alat berat, site, operator & work order kontraktor mining.
- [distributor-material-sparepart-logistics](https://github.com/sunarus/distributor-material-sparepart-logistics) — distributor material bangunan & spare part.

### Perkakas

- [Github](https://github.com/sunarus/Github) — GitHub Tools: backup repo, star tracker, Actions workflows.
- [Linux](https://github.com/sunarus/Linux) — skrip VPS Linux.

### Entri make.fun

- [btc-race-bot](https://github.com/sunarus/btc-race-bot) — bot trading BTC (Donchian breakout), lomba 24 jam.
- [btc-race-4h-bot](https://github.com/sunarus/btc-race-4h-bot) — bot scalping BTC (EMA trend ladder), lomba 4 jam.
- [boost-x-bot](https://github.com/sunarus/boost-x-bot) — entri "Boost make.fun's newest posts on X".

### Bug bounty

- [bug-bounty-skills](https://github.com/sunarus/bug-bounty-skills) — 76 skill untuk garap bug bounty: radar program, pengujian API/OAuth/wallet, audit kontrak (statis + fuzz), recon Solana & EVM, serangan identitas Okta/Entra, recon/nuclei, validasi, laporan & pipeline, plus mobile, vektor serangan DeFi, bypass autentikasi, keamanan pembayaran, dan ops profesional, serta XSS lanjut, SSRF lanjut, request smuggling & cache poisoning, client-side, monitoring recon berkelanjutan, subdomain takeover, GraphQL/WebSocket, dan injection/server-side (SQLi, SSTI, XXE, deserialisasi, file upload & LFI/RFI, command injection, NoSQL/LDAP), serta manajemen sesi, host header, web cache deception, mass assignment, clickjacking, CRLF, function-level access, webhook security, LLM prompt injection, dan captcha bypass, serta JWT, CORS, IDOR, CSRF, rate-limit, open redirect, dan prototype pollution. 53 di antaranya skill baru dari 8–11 Des 2026.

### Sales & Marketing Tools

- [sales-marketing-tools](https://github.com/sunarus/sales-marketing-tools) — 2 skill untuk cari pelanggan dan pelajari iklan kompetitor: lead-research-assistant dan competitive-ads-extractor.

### Trading

- [trading-skills](https://github.com/sunarus/trading-skills) — 14 skill trading, satu tugas satu alat: data live, prediksi, backtest & paper trading.

## Isi paket `dmi_core`

| Modul | Fungsi |
| --- | --- |
| `config.py` | Muat konfigurasi dari environment + file `.env` (parser stdlib, tanpa dependensi). Error jelas bila variabel wajib hilang. |
| `telegram.py` | Klien kecil Telegram Bot API: `send_message` dengan retry, timeout, dan mode dry-run. Termasuk helper escape MarkdownV2. |
| `state.py` | Penyimpanan state JSON atomik (tulis file sementara + `os.replace`) + dedup alert (`has_alerted` / `mark_alerted`). |
| `wallets.py` | Helper wallet **read-only**: validasi/normalisasi alamat EVM dan cek klaim airdrop lewat Northline Unclaimed API (gratis, tanpa key). |
| `solana.py` | Helper wallet Solana **read-only**: validasi alamat (decode base58 stdlib, tepat 32 byte) dan cek saldo SOL lewat JSON-RPC publik. Tidak pernah menandatangani atau mengirim apa pun. |
| `webapp.py` | Validasi initData Telegram Mini App (HMAC-SHA256, resep resmi Telegram) + cek umur `auth_date`. Melempar `WebAppValidationError` bila tanda tangan salah / kedaluwarsa / rusak. |
| `scheduler.py` | Helper waktu mint (WITA, UTC+8): `parse_time`, `opens_within`, dan `run_interval`. |
| `__main__.py` | Perintah `python -m dmi_core doctor` — periksa konfigurasi dan cek klaim wallet — dan `python -m dmi_core init NAMA` — buat kerangka bot baru. |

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
DMI Core v0.2.0 — doctor check
Konfigurasi:
  TELEGRAM_BOT_TOKEN: KOSONG
  TELEGRAM_CHAT_ID: KOSONG
  WATCH_WALLETS: 2 wallet
  ...
  0xbb7a...: openClaims=0, approxTotalUsd=0.0, sourcesChecked=14
Doctor selesai: semua OK.
```

Nilai rahasia (token) tidak pernah dicetak.

## Validasi initData Mini App

Server bot harus memastikan data dari Mini App memang berasal dari
Telegram. `validate_init_data` mengikuti resep resmi Telegram
(secret key = HMAC-SHA256 `"WebAppData"` atas bot token, data-check
string = pasangan `kunci=nilai` terurut digabung `\n`) dan memeriksa
umur `auth_date` (default maksimal 24 jam, bisa diubah lewat
`max_age`):

```python
from dmi_core import WebAppValidationError, validate_init_data

try:
    data = validate_init_data(init_data, bot_token)
except WebAppValidationError as exc:
    # tanda tangan salah, kedaluwarsa, atau input rusak — tolak
    raise
user = data["user"]  # sudah diurai jadi dict
```

Bot token jangan pernah masuk ke log atau ke kode yang di-commit.

## Helper Solana (read-only)

```python
from dmi_core import get_sol_balance, is_valid_solana_address

is_valid_solana_address("6W499qwexkC9v4vCNG8Z5pSZKUWVoArBW4X5stXWb9DZ")  # True
get_sol_balance("6W499qwexkC9v4vCNG8Z5pSZKUWVoArBW4X5stXWb9DZ")         # 12.34 (SOL)
```

Validasi alamat memakai decode base58 murni stdlib (tepat 32 byte,
tanpa dependensi baru). Saldo diambil dari JSON-RPC publik Solana
(`getBalance`); bila RPC gagal, error dilempar — tidak pernah
diam-diam mengembalikan 0. Modul ini tidak pernah menandatangani
atau mengirim transaksi.

## `dmi init` — scaffold bot baru

```bash
python -m dmi_core init bot-saya
python -m dmi_core init bot-saya --dir /path/ke/dir --force
```

Menulis `main.py` (bot `/start` + echo, polling getUpdates),
`.env.example`, `.gitignore`, dan `README.md` ke direktori baru.
Menolak menimpa file yang sudah ada, kecuali diberi `--force`.

## Contoh: `examples/echo-bot.py`

Satu bot lengkap yang memakai `load_config`, `TelegramClient`,
`StateStore`, dan `validate_init_data` (perintah `/webapp <initData>`):

```bash
cp .env.example .env   # isi TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
pip install -r requirements.txt
python examples/echo-bot.py
```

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
