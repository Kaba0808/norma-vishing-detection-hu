"""Kijelölt hívások hangjának és átiratának újragyártása (pl. szövegjavítás után).

A make_audio.py és a run_asr.py kihagyja a már elkészült hívásokat. Ez a szkript a megadott azonosítókat
kiveszi a data/audio/meta.jsonl-ből és a data/asr/*.jsonl-ből (előtte .bak mentés), így a következő
make_audio + run_asr futás CSAK ezeket gyártja újra.

    py scripts/rerender_prep.py S02-batch02-001 S09-batch04-001 ...
    py scripts/make_audio.py data\\raw\\batch02.jsonl ... data\\adv\\adv01.jsonl
    py scripts/run_asr.py
"""
import shutil
import sys
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
ids = set(sys.argv[1:])
REFWAV = ROOT / "data" / "frozen" / "REF600_ORIGINAL" / "wav"
if REFWAV.parent.exists():          # 24-es doksi: a 600-ORIGINAL hangja nem veszhet el – az eredeti .wav ide kerül
    REFWAV.mkdir(exist_ok=True)
    for i in sorted(ids):
        w, dst = ROOT / "data" / "audio" / f"{i}.wav", REFWAV / f"{i}.wav"
        if w.exists() and not dst.exists():
            shutil.copy2(w, dst)
            print(f"eredeti hang mentve: {dst.relative_to(ROOT)}")
for p in [ROOT / "data" / "audio" / "meta.jsonl"] + sorted((ROOT / "data" / "asr").glob("*.jsonl")):
    if not p.exists():
        continue
    shutil.copy(p, p.with_suffix(p.suffix + ".bak"))
    lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    keep = [l for l in lines if json.loads(l)["id"] not in ids]
    p.write_text("\n".join(keep) + "\n", encoding="utf-8")
    print(f"{p.name}: {len(lines) - len(keep)} sor törölve (mentés: {p.name}.bak)")
