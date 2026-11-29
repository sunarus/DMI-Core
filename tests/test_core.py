"""Test suite untuk DMI Core AI (unittest, stdlib saja).

Jalankan:  python3 -m unittest discover -s tests -v
"""

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dmi_core import __version__  # noqa: E402
from dmi_core.config import Config, ConfigError, load_config, parse_dotenv  # noqa: E402
from dmi_core.scheduler import WITA, opens_within, parse_time  # noqa: E402
from dmi_core.state import StateStore  # noqa: E402
from dmi_core.telegram import escape_markdown  # noqa: E402
from dmi_core.wallets import is_valid_evm_address, normalize_evm_address  # noqa: E402

VALID = "0xbb7ae3f19aafe374eecedec0d65611d445921826"
VALID_UPPER = "0xBB7AE3F19AAFE374EECED EC0D65611D445921826".replace(" ", "")  # uppercase hex, same address


class TestWallets(unittest.TestCase):
    def test_valid_lowercase(self):
        self.assertTrue(is_valid_evm_address(VALID))

    def test_valid_uppercase_hex(self):
        self.assertTrue(is_valid_evm_address(VALID_UPPER))

    def test_valid_with_whitespace(self):
        self.assertTrue(is_valid_evm_address("  " + VALID + "\n"))

    def test_invalid_too_short(self):
        self.assertFalse(is_valid_evm_address("0xbb7ae3f19aaf"))

    def test_invalid_no_prefix(self):
        self.assertFalse(is_valid_evm_address(VALID[2:]))

    def test_invalid_non_hex(self):
        self.assertFalse(is_valid_evm_address("0x" + "zz" * 20))

    def test_invalid_empty(self):
        self.assertFalse(is_valid_evm_address(""))

    def test_normalize_lowercases(self):
        self.assertEqual(normalize_evm_address(VALID_UPPER), VALID)

    def test_normalize_rejects_invalid(self):
        with self.assertRaises(ValueError):
            normalize_evm_address("bukan alamat")


class TestStateStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_when_missing(self):
        store = StateStore(self.path)
        self.assertEqual(store.data, {})

    def test_save_and_load_roundtrip(self):
        store = StateStore(self.path)
        store.set("foo", {"bar": [1, 2, 3]})
        store.mark_alerted("mint:mopes")
        store.save()
        reloaded = StateStore(self.path)
        self.assertEqual(reloaded.get("foo"), {"bar": [1, 2, 3]})
        self.assertTrue(reloaded.has_alerted("mint:mopes"))

    def test_dedup_seen(self):
        store = StateStore(self.path)
        self.assertFalse(store.seen("mint:x"))
        store.mark_alerted("mint:x")
        self.assertTrue(store.seen("mint:x"))
        self.assertFalse(store.seen("mint:y"))

    def test_save_is_atomic_no_temp_left(self):
        store = StateStore(self.path)
        store.set("a", 1)
        store.save()
        leftovers = list(Path(self.tmp.name).glob("*.tmp"))
        self.assertEqual(leftovers, [])
        self.assertTrue(self.path.is_file())
        self.assertEqual(json.loads(self.path.read_text()), {"a": 1})

    def test_corrupt_file_loads_empty(self):
        self.path.write_text("{bukan json", encoding="utf-8")
        store = StateStore(self.path)
        self.assertEqual(store.data, {})


class TestConfig(unittest.TestCase):
    def setUp(self):
        self._orig = dict(os.environ)
        for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "WATCH_WALLETS",
                    "STATE_PATH", "DRY_RUN"):
            os.environ.pop(key, None)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._orig)

    def test_missing_telegram_vars_error_lists_them(self):
        cfg = Config()
        with self.assertRaises(ConfigError) as ctx:
            cfg.require_telegram()
        self.assertIn("TELEGRAM_BOT_TOKEN", str(ctx.exception))
        self.assertIn("TELEGRAM_CHAT_ID", str(ctx.exception))

    def test_require_telegram_passes_when_set(self):
        cfg = Config(bot_token="tok", chat_id="123")
        cfg.require_telegram()  # tidak boleh raise

    def test_require_telegram_partial_missing(self):
        cfg = Config(bot_token="tok")
        with self.assertRaises(ConfigError) as ctx:
            cfg.require_telegram()
        self.assertIn("TELEGRAM_CHAT_ID", str(ctx.exception))
        self.assertNotIn("TELEGRAM_BOT_TOKEN", str(ctx.exception))

    def test_load_config_parses_wallets(self):
        os.environ["WATCH_WALLETS"] = f"{VALID}, 0xdfaefdb83108ac53251002425fc1152d3a6b0d5e"
        cfg = load_config(dotenv_path=None)
        self.assertEqual(len(cfg.wallets), 2)
        self.assertEqual(cfg.wallets[0], VALID)

    def test_describe_never_shows_secret(self):
        cfg = Config(bot_token="RAHASIA123", chat_id="123")
        described = cfg.describe()
        self.assertNotIn("RAHASIA123", json.dumps(described))
        self.assertEqual(described["TELEGRAM_BOT_TOKEN"], "terisi")

    def test_parse_dotenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "# komentar\n"
                'TELEGRAM_BOT_TOKEN="tok123"\n'
                "TELEGRAM_CHAT_ID='456'\n"
                "export DRY_RUN=1\n"
                "BARIS_TANPA_SAMA_DENGAN\n",
                encoding="utf-8",
            )
            values = parse_dotenv(env_file)
        self.assertEqual(values["TELEGRAM_BOT_TOKEN"], "tok123")
        self.assertEqual(values["TELEGRAM_CHAT_ID"], "456")
        self.assertEqual(values["DRY_RUN"], "1")
        self.assertNotIn("BARIS_TANPA_SAMA_DENGAN", values)


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 29, 12, 0, 0, tzinfo=WITA)

    def test_opens_within_24h(self):
        self.assertTrue(opens_within("2026-11-29T20:00:00+08:00", 24, now=self.now))

    def test_not_within_1h(self):
        self.assertFalse(opens_within("2026-11-29T20:00:00+08:00", 1, now=self.now))

    def test_already_opened_is_false(self):
        self.assertFalse(opens_within("2026-11-29T11:00:00+08:00", 24, now=self.now))

    def test_tba_is_false(self):
        self.assertFalse(opens_within("TBA", 24, now=self.now))
        self.assertFalse(opens_within(None, 24, now=self.now))
        self.assertFalse(opens_within("", 48, now=self.now))

    def test_naive_time_assumed_wita(self):
        parsed = parse_time("2026-11-29T20:00:00")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.tzinfo, WITA)

    def test_zulu_time(self):
        parsed = parse_time("2026-11-29T12:00:00Z")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed, datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))

    def test_boundary_exactly_at_limit(self):
        edge = self.now + timedelta(hours=24)
        self.assertTrue(opens_within(edge, 24, now=self.now))
        just_past = self.now + timedelta(hours=24, seconds=1)
        self.assertFalse(opens_within(just_past, 24, now=self.now))


class TestTelegramEscape(unittest.TestCase):
    def test_plain_text_unchanged(self):
        self.assertEqual(escape_markdown("Halo dunia, apa kabar?"), "Halo dunia, apa kabar?")

    def test_specials_escaped(self):
        escaped = escape_markdown("Harga *naik* 100% (diskon!) _murah_")
        self.assertEqual(escaped, r"Harga \*naik\* 100% \(diskon\!\) \_murah\_")

    def test_dots_and_dashes(self):
        escaped = escape_markdown("v1.2.3 - siap!")
        self.assertEqual(escaped, r"v1\.2\.3 \- siap\!")


class TestPackage(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "0.1.0")


if __name__ == "__main__":
    unittest.main()
