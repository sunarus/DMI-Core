"""Test helper Solana read-only (tanpa jaringan — RPC di-mock)."""

import unittest
from pathlib import Path
from unittest.mock import patch

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dmi_core.solana import (  # noqa: E402
    decode_base58,
    get_sol_balance,
    is_valid_solana_address,
)

# Wallet Solana asli dong (dipakai sebagai contoh alamat valid).
VALID = "6W499qwexkC9v4vCNG8Z5pSZKUWVoArBW4X5stXWb9DZ"
# System program: 32 byte nol — alamat valid.
SYSTEM_PROGRAM = "11111111111111111111111111111111"


class _FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)[:200]

    def json(self):
        return self._payload


def _rpc_ok(value_lamports):
    return _FakeResponse(
        200,
        {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 1}, "value": value_lamports}},
    )


class TestSolanaAddress(unittest.TestCase):
    def test_valid_user_wallet(self):
        self.assertTrue(is_valid_solana_address(VALID))

    def test_valid_system_program(self):
        self.assertTrue(is_valid_solana_address(SYSTEM_PROGRAM))

    def test_valid_with_whitespace(self):
        self.assertTrue(is_valid_solana_address("  " + VALID + "\n"))

    def test_invalid_empty(self):
        self.assertFalse(is_valid_solana_address(""))

    def test_invalid_too_short(self):
        self.assertFalse(is_valid_solana_address("6W499q"))

    def test_invalid_33_bytes(self):
        self.assertFalse(is_valid_solana_address("1" * 33))

    def test_invalid_char_zero(self):
        # '0' tidak ada dalam alfabet base58.
        self.assertFalse(
            is_valid_solana_address("6W499qwexkC9v4vCNG8Z5pSZKUWVoArBW4X5stXWb9D0")
        )

    def test_invalid_text(self):
        self.assertFalse(is_valid_solana_address("bukan alamat"))

    def test_decode_base58_leading_ones_are_zero_bytes(self):
        self.assertEqual(decode_base58("111"), b"\x00\x00\x00")

    def test_decode_base58_invalid_char_raises(self):
        with self.assertRaises(ValueError):
            decode_base58("0OIl")


class TestGetSolBalance(unittest.TestCase):
    @patch("dmi_core.solana.requests.post")
    def test_balance_converted_to_sol(self, mock_post):
        mock_post.return_value = _rpc_ok(1_500_000_000)
        self.assertEqual(get_sol_balance(VALID), 1.5)

    @patch("dmi_core.solana.requests.post")
    def test_zero_balance_returned_when_rpc_says_zero(self, mock_post):
        mock_post.return_value = _rpc_ok(0)
        self.assertEqual(get_sol_balance(VALID), 0.0)

    @patch("dmi_core.solana.requests.post")
    def test_rpc_http_error_raises(self, mock_post):
        mock_post.return_value = _FakeResponse(500, "Internal Server Error")
        with self.assertRaises(RuntimeError):
            get_sol_balance(VALID)

    @patch("dmi_core.solana.requests.post")
    def test_rpc_missing_result_raises(self, mock_post):
        mock_post.return_value = _FakeResponse(200, {"jsonrpc": "2.0", "id": 1})
        with self.assertRaises(RuntimeError):
            get_sol_balance(VALID)

    @patch("dmi_core.solana.requests.post")
    def test_invalid_address_raises_without_http(self, mock_post):
        with self.assertRaises(ValueError):
            get_sol_balance("bukan alamat")
        mock_post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
