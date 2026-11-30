"""Validasi initData Telegram Mini App (WebApp).

Dipakai server bot untuk memastikan data yang dikirim Mini App memang
berasal dari Telegram, bukan dipalsukan. Resep resmi Telegram:

- ``secret_key = HMAC-SHA256(key=b"WebAppData", msg=bot_token)``
- ``data_check_string`` = pasangan ``kunci=nilai`` (tanpa ``hash``),
  diurutkan menurut kunci, digabung ``"\\n"``.
- ``hash`` yang benar = HMAC-SHA256(key=secret_key,
  msg=data_check_string) dalam hex; dibandingkan dengan
  ``hmac.compare_digest`` (constant-time).

Modul ini murni stdlib (``hmac``, ``hashlib``, ``urllib.parse``,
``json``, ``time``) dan read-only: tidak pernah mengirim apa pun.

Contoh:

    from dmi_core import validate_init_data

    data = validate_init_data(init_data, bot_token)
    user = data["user"]  # dict: {"id": ..., "first_name": ..., ...}
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

# Umur maksimum initData yang diterima (detik). Telegram menyarankan
# memeriksa auth_date; 24 jam adalah default yang aman.
DEFAULT_MAX_AGE = 86400

# Toleransi jam server yang sedikit maju (detik).
_FUTURE_SKEW = 300


class WebAppValidationError(ValueError):
    """initData tidak valid: tanda tangan salah, kedaluwarsa, atau rusak."""


def _secret_key(bot_token: str) -> bytes:
    return hmac.new(
        b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256
    ).digest()


def _data_check_string(fields: dict[str, str]) -> str:
    return "\n".join(f"{key}={fields[key]}" for key in sorted(fields))


def validate_init_data(
    init_data: str,
    bot_token: str,
    *,
    max_age: int = DEFAULT_MAX_AGE,
    now: float | None = None,
) -> dict:
    """Validasi initData Mini App, kembalikan datanya sebagai dict.

    ``init_data`` adalah query string mentah dari ``Telegram.WebApp.initData``
    (mis. ``"query_id=...&user={...}&auth_date=...&hash=..."``).
    ``bot_token`` adalah token bot dari @BotFather — JANGAN pernah
    memasukkannya ke log atau ke kode yang di-commit.

    Mengembalikan dict semua field; field ``user`` (bila ada) sudah
    diurai dari JSON menjadi dict. Melempar :class:`WebAppValidationError`
    (subclass ValueError) bila:

    - input kosong / bukan query string yang bisa dibaca,
    - field ``hash`` atau ``auth_date`` hilang,
    - tanda tangan tidak cocok (data dipalsukan atau token salah),
    - ``auth_date`` lebih tua dari ``max_age`` detik (kedaluwarsa),
    - ``auth_date`` bukan angka atau ``user`` bukan JSON yang valid.

    ``now`` bisa diisi (epoch detik) untuk keperluan tes; bila kosong,
    memakai waktu sekarang.
    """
    if not bot_token:
        raise WebAppValidationError("bot_token wajib diisi")
    if not init_data or not isinstance(init_data, str):
        raise WebAppValidationError("initData kosong atau bukan teks")

    fields = dict(parse_qsl(init_data, keep_blank_values=True))
    if not fields:
        raise WebAppValidationError("initData tidak berisi field apa pun")

    received_hash = fields.pop("hash", None)
    if not received_hash:
        raise WebAppValidationError("initData tidak berisi field hash")

    auth_date_raw = fields.get("auth_date")
    if auth_date_raw is None:
        raise WebAppValidationError("initData tidak berisi field auth_date")
    try:
        auth_date = int(auth_date_raw)
    except ValueError:
        raise WebAppValidationError(
            f"auth_date bukan angka: {auth_date_raw!r}"
        ) from None

    expected = hmac.new(
        _secret_key(bot_token),
        _data_check_string(fields).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, received_hash.lower()):
        raise WebAppValidationError(
            "Tanda tangan initData tidak cocok — data mungkin dipalsukan "
            "atau bot_token salah."
        )

    current = time.time() if now is None else now
    if auth_date > current + _FUTURE_SKEW:
        raise WebAppValidationError("auth_date berada di masa depan")
    if current - auth_date > max_age:
        raise WebAppValidationError(
            f"initData kedaluwarsa: auth_date {auth_date} lebih tua dari "
            f"max_age {max_age} detik."
        )

    result: dict = dict(fields)
    result["auth_date"] = auth_date
    if "user" in result:
        try:
            parsed_user = json.loads(result["user"])
        except json.JSONDecodeError:
            raise WebAppValidationError("field user bukan JSON yang valid") from None
        if not isinstance(parsed_user, dict):
            raise WebAppValidationError("field user bukan objek JSON")
        result["user"] = parsed_user
    return result
