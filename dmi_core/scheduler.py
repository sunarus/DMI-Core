"""Penjadwal cek berkala + helper waktu mint (WITA, UTC+8).

Dua hal kecil yang dipakai semua bot DMI:

- :func:`parse_time` — membaca waktu mint dari berbagai format umum
  (ISO 8601 dengan/ tanpa zona waktu, ``"TBA"``/kosong berarti belum ada
  jadwal) menjadi datetime yang sadar zona waktu.
- :func:`opens_within` — menjawab "apakah mint ini buka dalam N jam
  ke depan?" berdasarkan waktu sekarang.
- :func:`run_interval` — menjalankan fungsi cek berulang dengan jeda
  tetap (dipakai bot yang berjalan terus-menerus; bot one-shot/cron
  tidak membutuhkannya).
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

# WITA = UTC+8.
WITA = timezone(timedelta(hours=8))


def parse_time(value: str | None) -> datetime | None:
    """Ubah teks waktu menjadi datetime sadar zona waktu, atau None.

    Menerima ISO 8601 (``2026-11-29T20:00:00+08:00``,
    ``2026-11-29T12:00:00Z``, atau tanpa zona waktu — dianggap WITA),
    serta nilai kosong/``"TBA"`` yang berarti jadwal belum diumumkan.
    Mengembalikan None bila nilai kosong, "TBA", atau tidak bisa dibaca.
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() in ("TBA", "TBD", "N/A", "-", "NONE"):
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=WITA)
    return parsed


def opens_within(
    value: str | datetime | None,
    hours: float,
    *,
    now: datetime | None = None,
) -> bool:
    """True bila mint buka dalam ``hours`` jam ke depan (dari ``now``).

    Mengembalikan False bila jadwal belum ada (TBA) atau sudah lewat.
    ``now`` bisa diisi untuk keperluan tes; bila kosong, memakai waktu
    sekarang dalam zona WITA.
    """
    moment = value if isinstance(value, datetime) else parse_time(value)
    if moment is None:
        return False
    current = now or datetime.now(WITA)
    if current.tzinfo is None:
        current = current.replace(tzinfo=WITA)
    delta = moment - current
    return timedelta(0) <= delta <= timedelta(hours=hours)


def run_interval(func, interval_seconds: float, *, stop_after: int | None = None):
    """Jalankan ``func`` berulang tiap ``interval_seconds`` detik.

    ``stop_after`` membatasi jumlah eksekusi (None = selamanya, sampai
    KeyboardInterrupt). Mengembalikan jumlah eksekusi yang sudah berjalan.
    """
    count = 0
    while stop_after is None or count < stop_after:
        func()
        count += 1
        if stop_after is None or count < stop_after:
            time.sleep(interval_seconds)
    return count
