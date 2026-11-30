"""Helper wallet Solana READ-ONLY.

Modul ini hanya membaca data publik. Tidak ada fungsi di sini yang
menandatangani transaksi, mengirim SOL/token, atau meminta/menyimpan
seed phrase dan private key — helper ini tidak membutuhkannya dan
tidak akan pernah memintanya.

Yang disediakan:
- validasi alamat Solana (decode base58 murni stdlib, harus tepat
  32 byte — tanpa dependensi baru);
- cek saldo SOL read-only lewat JSON-RPC publik Solana
  (``getBalance``), mengembalikan SOL sebagai float.

Saldo 0 hanya dikembalikan bila RPC memang menjawab 0 lamport; bila
RPC gagal, error dilempar — tidak pernah diam-diam mengembalikan 0.
"""

from __future__ import annotations

import requests

# Endpoint JSON-RPC publik Solana (tanpa API key).
SOLANA_RPC_URL = "https://api.mainnet-beta.solana.com"

# 1 SOL = 1_000_000_000 lamport.
LAMPORTS_PER_SOL = 1_000_000_000

_BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BASE58_INDEX = {ch: i for i, ch in enumerate(_BASE58_ALPHABET)}


def decode_base58(text: str) -> bytes:
    """Decode string base58 menjadi bytes (murni stdlib).

    Awalan ``'1'`` dihitung sebagai byte nol. Melempar ValueError bila
    ada karakter di luar alfabet base58.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("string base58 kosong")
    number = 0
    for ch in cleaned:
        if ch not in _BASE58_INDEX:
            raise ValueError(f"Karakter base58 tidak valid: {ch!r}")
        number = number * 58 + _BASE58_INDEX[ch]
    leading_ones = len(cleaned) - len(cleaned.lstrip("1"))
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    return b"\x00" * leading_ones + raw


def is_valid_solana_address(address: str) -> bool:
    """True bila address adalah alamat Solana yang valid (tepat 32 byte)."""
    if not address or not isinstance(address, str):
        return False
    try:
        return len(decode_base58(address)) == 32
    except ValueError:
        return False


def get_sol_balance(
    address: str,
    *,
    timeout: int = 15,
    rpc_url: str = SOLANA_RPC_URL,
) -> float:
    """Cek saldo SOL (read-only) untuk satu alamat Solana.

    Mengembalikan saldo dalam SOL sebagai float (lamport / 1e9).
    Melempar ValueError untuk alamat tidak valid, dan RuntimeError bila
    RPC menjawab error atau HTTP bukan 200. requests.RequestException
    dari kegagalan jaringan dibiarkan naik apa adanya.
    """
    cleaned = address.strip() if isinstance(address, str) else ""
    if not is_valid_solana_address(cleaned):
        raise ValueError(f"Bukan alamat Solana yang valid: {address!r}")

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getBalance",
        "params": [cleaned],
    }
    response = requests.post(rpc_url, json=payload, timeout=timeout)
    if response.status_code != 200:
        raise RuntimeError(
            f"Solana RPC HTTP {response.status_code}: {response.text[:200]}"
        )
    data = response.json()
    if not isinstance(data, dict) or "result" not in data:
        raise RuntimeError(
            f"Solana RPC mengembalikan data yang tidak dikenal: {str(data)[:200]}"
        )
    result = data["result"]
    if not isinstance(result, dict) or "value" not in result:
        raise RuntimeError(
            f"Solana RPC mengembalikan data yang tidak dikenal: {str(data)[:200]}"
        )
    lamports = result["value"]
    if not isinstance(lamports, int):
        raise RuntimeError(
            f"Solana RPC mengembalikan saldo yang tidak dikenal: {lamports!r}"
        )
    return lamports / LAMPORTS_PER_SOL
