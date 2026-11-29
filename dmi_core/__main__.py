"""Perintah ``python -m dmi_core`` — demo & doctor check.

Penggunaan:
    python -m dmi_core doctor     periksa konfigurasi + cek klaim wallet
    python -m dmi_core --help     bantuan

Perintah ``doctor``:
- menampilkan status konfigurasi (hanya "terisi"/"KOSONG", nilai rahasia
  seperti token TIDAK PERNAH dicetak),
- memvalidasi alamat wallet yang dikonfigurasi,
- melakukan cek klaim read-only untuk tiap wallet dan mencetak
  jumlah openClaims.

Doctor sengaja TIDAK membutuhkan token Telegram — ia tetap jalan walau
token belum diisi.
"""

from __future__ import annotations

import sys

from dmi_core import __version__
from dmi_core.config import ConfigError, load_config
from dmi_core.wallets import check_claims, is_valid_evm_address

USAGE = """DMI Core AI v{version}

Penggunaan:
  python -m dmi_core doctor     periksa konfigurasi + cek klaim wallet
  python -m dmi_core --help     tampilkan bantuan ini
"""


def cmd_doctor() -> int:
    """Jalankan doctor check, kembalikan 0 bila semua OK, 1 bila ada masalah."""
    print(f"DMI Core AI v{__version__} — doctor check")
    print("=" * 44)
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"Konfigurasi bermasalah: {exc}")
        return 1

    print("Konfigurasi:")
    for key, value in config.describe().items():
        print(f"  {key}: {value}")
    print()

    if not config.wallets:
        print("Tidak ada wallet yang dikonfigurasi (isi WATCH_WALLETS).")
        return 1

    problems = 0
    for address in config.wallets:
        if not is_valid_evm_address(address):
            print(f"  {address}: ALAMAT TIDAK VALID")
            problems += 1
            continue
        try:
            result = check_claims(address)
        except Exception as exc:  # noqa: BLE001 - laporkan apa pun yang gagal
            print(f"  {address}: cek klaim gagal ({exc})")
            problems += 1
            continue
        open_claims = result.get("openClaims", "?")
        total_usd = result.get("approxTotalUsd", "?")
        checked = result.get("sourcesChecked", "?")
        print(
            f"  {address}: openClaims={open_claims}, "
            f"approxTotalUsd={total_usd}, sourcesChecked={checked}"
        )

    print()
    if problems:
        print(f"Doctor selesai dengan {problems} masalah.")
        return 1
    print("Doctor selesai: semua OK.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print(USAGE.format(version=__version__))
        return 0
    if args[0] == "doctor":
        return cmd_doctor()
    print(f"Perintah tidak dikenal: {args[0]!r}\n")
    print(USAGE.format(version=__version__))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
