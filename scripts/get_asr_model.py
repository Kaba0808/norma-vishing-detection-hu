"""Magyar Whisper-modell előkészítése faster-whisperhez (CTranslate2, int8).

A modelleket sarpba (korábban a "Hungarians" szervezet) teszi közzé; a régi Hungarians/* tárolók
már nem érhetők el. A szkript több jelöltet próbál sorban, és az első elérhetőt konvertálja.

Egyszeri előfeltétel (csak a konvertáláshoz):
    py -m pip install transformers torch --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple

Használat:
    py scripts/get_asr_model.py --probe          # csak megnézi, mely jelöltek érhetők el
    py scripts/get_asr_model.py                  # small (ajánlott a laptopra), ha nincs: base
    py scripts/get_asr_model.py --size base      # telefonos célmodell (zaj-augmentált)
    py scripts/get_asr_model.py --size turbo     # legpontosabb, Kaggle GPU-ra
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")  # elmentett, lejárt token ne okozzon 401-et

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = {
    "small": ["sarpba/whisper-hu-small-finetuned-V2", "sarpba/whisper-hu-small-finetuned",
              "sarpba/whisper-small-hungarian_v1"],
    "base": ["sarpba/whisper-base-hungarian_v4", "sarpba/whisper-hu-base-finetuned-V2",
             "sarpba/whisper-base-hungarian_v1"],
    "turbo": ["sarpba/whisper-hu-large-v3-turbo-finetuned"],
}
EXTRA_FILES = ["tokenizer.json", "preprocessor_config.json"]


def available(repo: str) -> bool:
    from huggingface_hub import HfApi
    try:
        HfApi().model_info(repo, token=False)
        return True
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", choices=["auto", *CANDIDATES], default="auto")
    ap.add_argument("--quantization", default="int8")
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()

    if args.probe:
        for size, repos in CANDIDATES.items():
            for r in repos:
                print(f"  [{size:<5}] {r:<48} {'ELÉRHETŐ' if available(r) else '-'}")
        return 0

    order = ["small", "base"] if args.size == "auto" else [args.size]
    repo = size = None
    for s in order:
        for r in CANDIDATES[s]:
            print(f"Próba: {r} ...", end=" ")
            if available(r):
                print("ok")
                repo, size = r, s
                break
            print("nem elérhető")
        if repo:
            break
    if not repo:
        print("Egyik jelölt sem érhető el. Futtasd: py scripts\\get_asr_model.py --probe, és küldd el az eredményt.")
        return 1

    out = ROOT / "models" / "asr" / f"whisper-{size}-hu-ct2"
    if (out / "model.bin").exists():
        print(f"Már megvan: {out}")
        return 0

    from huggingface_hub import snapshot_download
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        from ctranslate2.converters import TransformersConverter
    except ImportError as e:
        print(f"Hiányzó csomag ({e}). Telepítés:\n  py -m pip install transformers torch --index-url "
              "https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple")
        return 1

    print(f"Letöltés: {repo}")
    local = Path(snapshot_download(repo, token=False,
                                   allow_patterns=["*.json", "*.safetensors", "*.bin", "*.txt", "*.model"]))
    copy = [f for f in EXTRA_FILES if (local / f).exists()]
    print(f"Konvertálás CTranslate2-re ({args.quantization}) -> {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        TransformersConverter(str(local), copy_files=copy).convert(str(out), quantization=args.quantization, force=True)
    except Exception as e:  # noqa: BLE001
        print(f"[HIBA] Konvertálás sikertelen: {type(e).__name__}: {e}")
        print("Másold be ezt a hibát a chatbe (valószínűleg transformers-verzió ütközés).")
        return 1
    (out / "SOURCE.txt").write_text(repo + "\n", encoding="utf-8")
    print(f"\nKész ({repo}). Próba:\n  py scripts\\run_asr.py --limit 3")
    return 0


if __name__ == "__main__":
    sys.exit(main())
