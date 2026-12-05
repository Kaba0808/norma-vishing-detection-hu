"""600-ORIGINAL referencia befagyasztása (24-es doksi, 1. pont).

A jelenlegi 600 hívás minden kiértékeléshez szükséges állapotát egy írásvédett pillanatképbe másolja:
  data/frozen/REF600_ORIGINAL/
    v2_raw/*.jsonl        – a v3 címkékkel épített hívások (data/v2/raw)
    raw/*.jsonl           – a nyers hívások (data/raw)
    asr.jsonl             – a gépi átiratok (data/asr/whisper-small-hu-ct2.jsonl), csak a 600 hívásé
    audio_meta.jsonl      – a hang metaadatai (data/audio/meta.jsonl), csak a 600 hívásé
    spec/                 – taxonomy, policy, relabel_v2/v3, plan_v3/v4 (a címkézés szabályai ebben az állapotban)
    ids.txt               – a 600 azonosító
    MANIFEST.sha256       – minden fenti fájl és MINDEN hangfájl (data/audio/<id>.wav) SHA-256 kivonata
A hangfájlokat NEM másolja (1,2 GB): a kivonatuk rögzül, és a rerender_prep.py újrarenderelés előtt az eredeti
.wav-ot ide menti (wav/). Így a 600-ORIGINAL bármikor bitre pontosan ellenőrizhető:  py scripts/freeze_reference.py --verify

    py scripts/freeze_reference.py            # egyszer, most
    py scripts/freeze_reference.py --verify   # bármikor: eltér-e valami a rögzített állapottól
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "data" / "frozen" / "REF600_ORIGINAL"
SPEC = ["taxonomy.yaml", "policy_v2.yaml", "relabel_v2.tsv", "relabel_v3.tsv", "plan_v3.csv", "plan_v4.csv",
        "labeling_schema.md", "generalasi_stilus_v4.md"]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_jsonl(p: Path, rows):
    p.write_bytes(("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n").encode("utf-8"))


def freeze():
    if REF.exists():
        sys.exit(f"Már létezik: {REF}. A referencia egyszer fagyasztható; ellenőrzés: --verify")
    (REF / "v2_raw").mkdir(parents=True)
    (REF / "raw").mkdir()
    (REF / "spec").mkdir()
    (REF / "wav").mkdir()
    ids = []
    for f in sorted((ROOT / "data" / "v2" / "raw").glob("*.jsonl")):
        rows = read_jsonl(f)
        ids += [r["id"] for r in rows]
        write_jsonl(REF / "v2_raw" / f.name, rows)          # LF sorvég, platformtól függetlenül
    for f in sorted((ROOT / "data" / "raw").glob("*.jsonl")):
        write_jsonl(REF / "raw" / f.name, read_jsonl(f))
    idset = set(ids)
    assert len(idset) == len(ids) == 600, f"{len(ids)} hívás / {len(idset)} egyedi azonosító – 600 kellene"
    asr = [r for r in read_jsonl(ROOT / "data" / "asr" / "whisper-small-hu-ct2.jsonl") if r["id"] in idset]
    meta = [r for r in read_jsonl(ROOT / "data" / "audio" / "meta.jsonl") if r["id"] in idset]
    assert len({r["id"] for r in asr}) == 600 and len({r["id"] for r in meta}) == 600, "hiányzó átirat vagy metaadat"
    write_jsonl(REF / "asr.jsonl", sorted(asr, key=lambda r: r["id"]))
    write_jsonl(REF / "audio_meta.jsonl", sorted(meta, key=lambda r: r["id"]))
    for s in SPEC:
        if (ROOT / "data_spec" / s).exists():
            shutil.copy2(ROOT / "data_spec" / s, REF / "spec" / s)
    (REF / "ids.txt").write_text("\n".join(sorted(ids)) + "\n", encoding="utf-8")
    lines = []
    for p in sorted(x for x in REF.rglob("*") if x.is_file()):
        lines.append(f"{sha(p)}  {p.relative_to(REF).as_posix()}")
    missing_wav = []
    for i in sorted(ids):
        w = ROOT / "data" / "audio" / f"{i}.wav"
        if w.exists():
            lines.append(f"{sha(w)}  audio/{i}.wav")
        else:
            missing_wav.append(i)
    (REF / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REF / "FROZEN_AT.txt").write_text(datetime.now().isoformat(timespec="seconds") + "\n", encoding="utf-8")
    for p in REF.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    print(f"Befagyasztva: {REF}  | 600 hívás, {len(lines)} kivonat" + (f" | hiányzó wav: {len(missing_wav)}" if missing_wav else ""))


def verify() -> int:
    man = REF / "MANIFEST.sha256"
    if not man.exists():
        print("Nincs befagyasztott referencia.")
        return 1
    bad = []
    for line in man.read_text(encoding="utf-8").splitlines():
        h, rel = line.split("  ", 1)
        if rel.startswith("audio/"):
            saved = REF / "wav" / Path(rel).name          # újrarenderelés előtt ide mentett eredeti
            p = saved if saved.exists() else ROOT / "data" / rel
        else:
            p = REF / rel
        if not p.exists() or sha(p) != h:
            bad.append(rel)
    if bad:
        print(f"ELTÉRÉS a 600-ORIGINAL referenciától: {len(bad)} fájl, pl. {bad[:5]}")
        return 1
    print("600-ORIGINAL: minden kivonat egyezik.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    sys.exit(verify() if a.verify else freeze())
