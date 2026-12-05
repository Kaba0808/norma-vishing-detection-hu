"""1. lépcsős (huBERT) megszólalásszintű valószínűségek átlaga több seedre – a VÉGSŐ modellhez (Kaggle 2).

    py scripts/ensemble_probs.py results/hubert_v2_tags_turn_probs_asr.jsonl results/hubert_v2_tags_s43_turn_probs_asr.jsonl \
        results/hubert_v2_tags_s44_turn_probs_asr.jsonl --out results/hubert_v2_tags_ens_turn_probs_asr.jsonl

Minden (id, i) sornak minden fájlban szerepelnie kell (különben leáll). A "probs" és a "req" szótárakat kulcsonként átlagolja.
A *_refO.jsonl változatok ugyanígy átlagolhatók.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for f in a.files:
        rows.append({(r["id"], r["i"]): r for r in (json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip())})
    keys = set(rows[0])
    if any(set(r) != keys for r in rows):
        sys.exit("A fájlok (id, megszólalás) halmaza eltér – nem átlagolható.")
    with open(a.out, "w", encoding="utf-8") as fo:
        for k in sorted(keys):
            o = {"id": k[0], "i": k[1]}
            for field in ("probs", "req", "role"):
                if field in rows[0][k]:
                    o[field] = {t: round(sum(r[k][field][t] for r in rows) / len(rows), 4) for t in rows[0][k][field]}
            fo.write(json.dumps(o) + "\n")
    print(f"{len(a.files)} fájl átlaga, {len(keys)} megszólalás → {a.out}")


if __name__ == "__main__":
    main()
