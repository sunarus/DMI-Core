"""Test validasi initData Telegram Mini App (tanpa jaringan).

Vektor tes dihitung di sini dengan hmac dari token yang diketahui,
mengikuti resep resmi Telegram — jadi tes tidak bergantung pada
data dari luar.
"""

import hashlib
import hmac
import json
import unittest
from pathlib import Path
from urllib.parse import urlencode

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dmi_core.webapp import WebAppValidationError, validate_init_data  # noqa: E402

TOKEN = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
WRONG_TOKEN = "999999:ZZZ-wrong-token"
USER = {"id": 12345, "first_name": "Sunarto", "username": "catizenzou"}
AUTH_DATE = 1796000000
NOW = AUTH_DATE + 100  # 100 detik setelah auth_date: masih segar


def _signed_init_data(token=TOKEN, auth_date=AUTH_DATE, user=USER, extra=None):
    """Bangun initData yang valid (tanda tangan dihitung seperti Telegram)."""
    fields = {
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": json.dumps(user, separators=(",", ":")),
        "auth_date": str(auth_date),
    }
    if extra:
        fields.update(extra)
    check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    signature = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    fields["hash"] = signature
    return urlencode(fields)


class TestValidateInitData(unittest.TestCase):
    def test_valid_returns_parsed_user(self):
        data = validate_init_data(_signed_init_data(), TOKEN, now=NOW)
        self.assertEqual(data["user"]["id"], 12345)
        self.assertEqual(data["user"]["first_name"], "Sunarto")
        self.assertEqual(data["auth_date"], AUTH_DATE)
        self.assertEqual(data["query_id"], "AAHdF6IQAAAAAN0XohDhrOrc")

    def test_tampered_user_rejected(self):
        raw = _signed_init_data()
        tampered = raw.replace("Sunarto", "Penipu")
        with self.assertRaises(WebAppValidationError):
            validate_init_data(tampered, TOKEN, now=NOW)

    def test_wrong_token_rejected(self):
        with self.assertRaises(WebAppValidationError):
            validate_init_data(_signed_init_data(), WRONG_TOKEN, now=NOW)

    def test_missing_hash_rejected(self):
        raw = _signed_init_data()
        fields = dict(pair.split("=", 1) for pair in raw.split("&"))
        no_hash = "&".join(f"{k}={v}" for k, v in fields.items() if k != "hash")
        with self.assertRaises(WebAppValidationError):
            validate_init_data(no_hash, TOKEN, now=NOW)

    def test_missing_auth_date_rejected(self):
        fields = {
            "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
            "user": json.dumps(USER, separators=(",", ":")),
        }
        check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        fields["hash"] = hmac.new(
            secret, check_string.encode(), hashlib.sha256
        ).hexdigest()
        with self.assertRaises(WebAppValidationError):
            validate_init_data(urlencode(fields), TOKEN, now=NOW)

    def test_expired_rejected(self):
        with self.assertRaises(WebAppValidationError):
            validate_init_data(_signed_init_data(), TOKEN, now=AUTH_DATE + 90000)

    def test_expired_accepted_with_bigger_max_age(self):
        data = validate_init_data(
            _signed_init_data(), TOKEN, now=AUTH_DATE + 90000, max_age=200000
        )
        self.assertEqual(data["user"]["id"], 12345)

    def test_future_auth_date_rejected(self):
        with self.assertRaises(WebAppValidationError):
            validate_init_data(_signed_init_data(), TOKEN, now=AUTH_DATE - 1000)

    def test_empty_input_rejected(self):
        with self.assertRaises(WebAppValidationError):
            validate_init_data("", TOKEN, now=NOW)

    def test_malformed_user_json_rejected(self):
        with self.assertRaises(WebAppValidationError):
            validate_init_data(
                _signed_init_data(user="{bukan json"), TOKEN, now=NOW
            )

    def test_uppercase_hash_accepted(self):
        raw = _signed_init_data()
        # Naikkan huruf hash saja: ambil field hash lalu uppercase nilainya.
        pairs = raw.split("&")
        fixed = []
        for pair in pairs:
            key, _, value = pair.partition("=")
            if key == "hash":
                value = value.upper()
            fixed.append(f"{key}={value}")
        data = validate_init_data("&".join(fixed), TOKEN, now=NOW)
        self.assertEqual(data["user"]["id"], 12345)

    def test_error_is_value_error(self):
        with self.assertRaises(ValueError):
            validate_init_data("bukan=initdata", TOKEN, now=NOW)


if __name__ == "__main__":
    unittest.main()
