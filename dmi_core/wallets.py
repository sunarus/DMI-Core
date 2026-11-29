"""Helper wallet READ-ONLY.

Modul ini hanya membaca data publik. Tidak ada fungsi di sini yang
menandatangani transaksi, mengklaim token, menggerakkan dana, atau
meminta/menyimpan seed phrase dan private key. Jangan pernah mengirim
seed phrase atau private key ke bot mana pun — helper ini tidak
membutuhkannya dan tidak akan pernah memintanya.

Yang disediakan:
- validasi & normalisasi alamat EVM (``0x`` + 40 digit hex);
- cek klaim airdrop read-only lewat Northline Unclaimed API (gratis,
  tanpa API key): ``GET /v1/summary?address=<evm>``.
"""

from __future__ import annotations

import re

import requests

NORTHLINE_BASE = "https://northline-unclaimed.northline-c86.workers.dev"

_EVM_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def is_valid_evm_address(address: str) -> bool:
    """True bila address berbentuk ``0x`` + 40 digit hex."""
    return bool(address and _EVM_RE.match(address.strip()))


def normalize_evm_address(address: str) -> str:
    """Normalisasi alamat EVM ke huruf kecil (checksum tidak dihitung).

    Melempar ValueError bila formatnya bukan alamat EVM yang valid.
    """
    cleaned = address.strip()
    if not is_valid_evm_address(cleaned):
        raise ValueError(f"Bukan alamat EVM yang valid: {address!r}")
    return cleaned.lower()


def check_claims(address: str, *, timeout: int = 15) -> dict:
    """Cek klaim airdrop (read-only) untuk satu alamat EVM.

    Mengembalikan dict hasil API Northline, minimal berisi:
    ``openClaims`` (int), ``approxTotalUsd`` (float), ``sourcesChecked``.
    Melempar ValueError untuk alamat tidak valid, dan
    requests.RequestException / RuntimeError bila API gagal.
    """
    normalized = normalize_evm_address(address)
    url = f"{NORTHLINE_BASE}/v1/summary"
    response = requests.get(url, params={"address": normalized}, timeout=timeout)
    if response.status_code != 200:
        raise RuntimeError(
            f"Northline API HTTP {response.status_code}: {response.text[:200]}"
        )
    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError("Northline API mengembalikan data yang tidak dikenal")
    return data
