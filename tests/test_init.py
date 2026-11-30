"""Test `dmi init` scaffold + contoh bot (tanpa jaringan)."""

import py_compile
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dmi_core.__main__ import cmd_init  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_FILES = ("main.py", ".env.example", ".gitignore", "README.md")


class TestDmiInit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_creates_all_files(self):
        target = self.base / "demo-bot"
        self.assertEqual(cmd_init(["demo-bot", "--dir", str(target)]), 0)
        for filename in EXPECTED_FILES:
            self.assertTrue((target / filename).is_file(), filename)
        self.assertIn("demo-bot", (target / "README.md").read_text())
        self.assertIn("TELEGRAM_BOT_TOKEN", (target / ".env.example").read_text())
        self.assertIn(".env", (target / ".gitignore").read_text())

    def test_scaffold_main_compiles(self):
        target = self.base / "demo-bot"
        cmd_init(["demo-bot", "--dir", str(target)])
        py_compile.compile(str(target / "main.py"), doraise=True)

    def test_refuses_overwrite_without_force(self):
        target = self.base / "demo-bot"
        self.assertEqual(cmd_init(["demo-bot", "--dir", str(target)]), 0)
        marker = target / "main.py"
        marker.write_text("# diubah dong\n", encoding="utf-8")
        self.assertEqual(cmd_init(["demo-bot", "--dir", str(target)]), 1)
        self.assertEqual(marker.read_text(encoding="utf-8"), "# diubah dong\n")

    def test_force_overwrites(self):
        target = self.base / "demo-bot"
        cmd_init(["demo-bot", "--dir", str(target)])
        marker = target / "main.py"
        marker.write_text("# diubah dong\n", encoding="utf-8")
        self.assertEqual(cmd_init(["demo-bot", "--dir", str(target), "--force"]), 0)
        self.assertNotIn("diubah dong", marker.read_text(encoding="utf-8"))

    def test_default_dir_is_cwd_subdir(self):
        import os

        old_cwd = os.getcwd()
        os.chdir(self.base)
        try:
            self.assertEqual(cmd_init(["my-bot"]), 0)
            self.assertTrue((self.base / "my-bot" / "main.py").is_file())
        finally:
            os.chdir(old_cwd)

    def test_invalid_name_rejected(self):
        self.assertEqual(cmd_init(["bot saya!"]), 1)
        self.assertEqual(cmd_init(["../kabur"]), 1)

    def test_missing_name_rejected(self):
        self.assertEqual(cmd_init([]), 1)

    def test_unknown_option_rejected(self):
        self.assertEqual(cmd_init(["demo-bot", "--tidak-ada"]), 1)


class TestExamples(unittest.TestCase):
    def test_echo_bot_compiles(self):
        py_compile.compile(str(REPO_ROOT / "examples" / "echo-bot.py"), doraise=True)

    def test_echo_bot_does_not_run_on_import(self):
        # Nama file memakai '-' sehingga tidak bisa di-import biasa;
        # muat lewat importlib dari path file.
        import importlib.util

        echo_path = REPO_ROOT / "examples" / "echo-bot.py"
        spec = importlib.util.spec_from_file_location("echo_bot", echo_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # hanya definisi, main() tidak jalan
        self.assertTrue(callable(module.main))
        self.assertTrue(callable(module.handle_update))
        # Tidak ada efek samping: tidak ada state.json yang dibuat.
        self.assertFalse((REPO_ROOT / "examples" / "state.json").exists())


if __name__ == "__main__":
    unittest.main()
