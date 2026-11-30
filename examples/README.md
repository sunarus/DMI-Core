# Contoh bot DMI

Satu bot lengkap yang menunjukkan cara memakai paket `dmi_core`:
konfigurasi (`.env`), `TelegramClient`, `StateStore` (dedup), dan
`validate_init_data` untuk Mini App.

## Menjalankan

Dari root repo DMI-Core:

```bash
cp .env.example .env   # isi TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
pip install -r requirements.txt
python examples/echo-bot.py
```

## Perintah bot

- `/start` — sapaan.
- teks apa pun — di-echo kembali (sekali saja per `message_id`).
- `/webapp <initData>` — contoh validasi initData Mini App: bot
  memeriksa tanda tangan dan umur data, lalu membalas siapa user-nya.
  Tanpa argumen, bot menjelaskan cara kerja validasi initData.

Di Mini App sungguhan, frontend mengirim `Telegram.WebApp.initData`
ke server, lalu server memanggil:

```python
from dmi_core import validate_init_data

data = validate_init_data(init_data, bot_token)
user = data["user"]  # {"id": ..., "first_name": ..., ...}
```

File `echo-bot.py` tidak menjalankan apa pun saat di-import — bot
hanya jalan bila dieksekusi langsung.
