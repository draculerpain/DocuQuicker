"""Build a standalone Windows executable for DocuQuicker using PyInstaller."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    entry_script = root / "main.py"
    data_dir = root / "docuquick" / "data"
    output_exe = root / "dist" / "DocuQuicker.exe"

    if not entry_script.is_file():
        print(f"[ERROR] Entry script not found: {entry_script}", file=sys.stderr)
        return 1

    if not data_dir.is_dir():
        print(f"[ERROR] Data directory not found: {data_dir}", file=sys.stderr)
        return 1

    if importlib.util.find_spec("PyInstaller") is None:
        print(
            "[ERROR] PyInstaller is not installed in the current Python environment.\n"
            f"        Install it with: {sys.executable} -m pip install pyinstaller",
            file=sys.stderr,
        )
        return 1

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name",
        "DocuQuicker",
        "--add-data",
        "docuquick/data;docuquick/data",
        "main.py",
    ]

    print(f"Building DocuQuicker with: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, cwd=root, check=False)
    except OSError as exc:
        print(f"[ERROR] Failed to launch PyInstaller: {exc}", file=sys.stderr)
        return 1

    if result.returncode != 0:
        print(
            f"[ERROR] PyInstaller failed with exit code {result.returncode}.",
            file=sys.stderr,
        )
        return result.returncode

    if output_exe.is_file():
        print(f"\n[OK] Build complete! Executable created at: {output_exe}")
    else:
        print(
            "\n[WARNING] PyInstaller finished, but the expected executable was not found at:\n"
            f"          {output_exe}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
