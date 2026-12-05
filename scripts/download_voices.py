"""A magyar Piper-hangok letöltése a models/piper mappába.

Használat:  py scripts/download_voices.py
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/hu/hu_HU"
VOICES = ["anna", "berta", "imre"]  # medium minőség
OUT = Path(__file__).resolve().parents[1] / "models" / "piper"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    failed = []
    for name in VOICES:
        for ext in (".onnx", ".onnx.json"):
            fname = f"hu_HU-{name}-medium{ext}"
            dst = OUT / fname
            if dst.exists() and dst.stat().st_size > 0:
                print(f"[megvan] {fname}")
                continue
            url = f"{BASE}/{name}/medium/{fname}"
            try:
                print(f"[letöltés] {url}")
                urllib.request.urlretrieve(url, dst)
            except Exception as e:  # noqa: BLE001
                print(f"[HIBA] {fname}: {e}")
                failed.append(fname)
                if dst.exists():
                    dst.unlink()
    print("\nKész." if not failed else f"\nNem sikerült: {failed}")
    print(f"Hangok helye: {OUT}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
