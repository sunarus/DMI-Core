"""Penyimpanan state JSON dengan penulisan atomik + dedup alert.

State disimpan sebagai satu file JSON. Penulisan dilakukan secara atomik:
tulis ke file sementara di direktori yang sama, lalu ganti (``os.replace``)
sehingga file tidak pernah berada dalam keadaan setengah tertulis bila
proses mati di tengah jalan.

Dipakai bot untuk mengingat alert apa saja yang sudah dikirim, supaya
alert yang sama tidak dikirim dua kali.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


class StateStore:
    """Satu file JSON state dengan penulisan atomik."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.data: dict = self._load()

    def _load(self) -> dict:
        if not self.path.is_file():
            return {}
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        return loaded if isinstance(loaded, dict) else {}

    def save(self) -> None:
        """Simpan state secara atomik (temp file + os.replace)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=self.path.name + ".", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
            os.replace(tmp_name, self.path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def get(self, key: str, default=None):
        return self.data.get(key, default)

    def set(self, key: str, value) -> None:
        self.data[key] = value

    def has_alerted(self, key: str) -> bool:
        """True bila alert dengan kunci ini sudah pernah ditandai."""
        alerted = self.data.get("alerted", {})
        return bool(isinstance(alerted, dict) and alerted.get(key))

    def mark_alerted(self, key: str) -> None:
        """Tandai alert dengan kunci ini sebagai sudah terkirim."""
        alerted = self.data.get("alerted")
        if not isinstance(alerted, dict):
            alerted = {}
            self.data["alerted"] = alerted
        alerted[key] = True

    def seen(self, key: str) -> bool:
        """Alias singkat untuk has_alerted (dedup)."""
        return self.has_alerted(key)
