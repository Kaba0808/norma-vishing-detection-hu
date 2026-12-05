"""Holdout lepecsételése (24-es doksi, 2.3): a holdout/<rész>/ minden fájljának SHA-256 kivonata + összesítő kivonat.

    py scripts/seal_holdout.py HX          # lepecsételés (SEAL.sha256), és kiírja az összesítő kivonatot
    py scripts/seal_holdout.py HX --verify # ellenőrzés: változott-e valami a pecsét óta
A kimenet NEM tartalmaz szöveget a hívásokból: csak darabszámot, címkeeloszlást és kivonatot – így a fejlesztő
(és a fejlesztést segítő MI) a holdout tartalmát nem látja.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    base = ROOT / "holdout" / a.part
    files = sorted(p for p in base.rglob("*") if p.is_file() and p.name not in ("SEAL.sha256", "ACCESS_LOG.txt"))
    lines = [f"{sha(p)}  {p.relative_to(base).as_posix()}" for p in files]
    total = hashlib.sha256("\n".join(lines).encode()).hexdigest()
    seal = base / "SEAL.sha256"
    if a.verify:
        old = seal.read_text(encoding="utf-8").splitlines() if seal.exists() else []
        ok = old[:-1] == lines
        print("PECSÉT RENDBEN" if ok else "ELTÉRÉS A PECSÉTTŐL", "| összesítő:", total)
        sys.exit(0 if ok else 1)
    seal.write_text("\n".join(lines) + f"\nTOTAL {total}\n", encoding="utf-8")
    n, lab = 0, collections.Counter()
    for p in base.glob("raw/*.jsonl"):
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip():
                d = json.loads(l)
                n += 1
                lab[(d["label"], d["scenario"])] += 1
    print(f"Lepecsételve: {len(files)} fájl | {n} hívás | csalás {sum(v for k, v in lab.items() if k[0] == 'scam')}, "
          f"valódi {sum(v for k, v in lab.items() if k[0] == 'legit')} | forgatókönyvek: {len({k[1] for k in lab})}")
    print(f"ÖSSZESÍTŐ KIVONAT: {total}")


if __name__ == "__main__":
    main()
