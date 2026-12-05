"""REF-O (600-ORIGINAL, befagyasztott) változat betöltése a fold-modellel való pontozáshoz (24-es doksi 1. pont, 6. alpont).

A REF-O ugyanazokat az azonosítókat használja, mint a mostani (REF-C) korpusz régi 600 hívása. A CV-ben minden REF-O
hívást az a fold-modell pontoz, amelynek a tesztfoldjában a hívás REF-C változata van – így nincs szivárgás, és a két
változat ugyanazzal a modellel hasonlítható össze.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import apply_asr, load_dialogs  # noqa: E402


def load_refo(ref_dir: str, text: str) -> dict:
    ref = Path(ref_dir)
    if not (ref / "v2_raw").is_dir():
        sys.exit(f"--extra-test: nincs {ref / 'v2_raw'} (a REF-O pillanatkép hiányzik vagy rossz az útvonal)")
    D = load_dialogs(str(ref / "v2_raw" / "*.jsonl"))
    if text == "asr":
        if not (ref / "asr.jsonl").is_file():
            sys.exit(f"--extra-test: nincs {ref / 'asr.jsonl'}")
        D = apply_asr(D, str(ref / "asr.jsonl"))
    print(f"REF-O: {len(D)} hívás betöltve ({ref})")
    return {d["id"]: d for d in D}


def refo_path(p: str) -> str:
    """results/x.jsonl → results/x_refO.jsonl"""
    q = Path(p)
    return str(q.with_name(q.stem + "_refO" + q.suffix))
