"""Seed-együttes (24-es doksi 3.1): több seed hívásonkénti, megszólalásonkénti pontszámainak átlaga.

    py scripts/ensemble_scores.py results/scores_A.json results/scores_A_s43.json results/scores_A_s44.json --out results/scores_A_ens.json

Csak a minden fájlban szereplő, azonos hosszú pontszámsorú hívások kerülnek be (eltérés → hiba). Kiírja a seedek közti
szórást is (AUC és felismerés ≤5%), ami a stabilitás-mutató.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, load_dialogs  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--labels", default=str(ROOT / "data" / "v2" / "raw" / "*.jsonl"),
                    help="címkeforrás (REF-O-hoz: data/frozen/REF600_ORIGINAL/v2_raw/*.jsonl)")
    a = ap.parse_args()
    S = [{k: np.array(v) for k, v in json.loads(Path(f).read_text(encoding="utf-8")).items()} for f in a.files]
    ids = sorted(set.intersection(*[set(s) for s in S]))
    if any(len(s) != len(ids) for s in S):
        print(f"FIGYELEM: a fájlok azonosítóhalmaza eltér – a közös {len(ids)} hívás kerül be.")
    bad = [i for i in ids if len({len(s[i]) for s in S}) != 1]
    if bad:
        sys.exit(f"Eltérő pontszámsor-hossz a seedek között: {bad[:5]}")
    ens = {i: np.mean([s[i] for s in S], axis=0) for i in ids}
    Path(a.out).write_text(json.dumps({k: [round(float(x), 4) for x in v] for k, v in ens.items()}), encoding="utf-8")
    lab = {d["id"]: d["label"] == "scam" for d in load_dialogs(a.labels)}
    y = np.array([lab[i] for i in ids])

    def met(s):
        m = np.array([s[i].max() for i in ids])
        lm = np.sort(m[~y])[::-1]
        thr = lm[int(np.floor(0.05 * len(lm)))]
        return roc_auc_score(y, m), float(np.mean(m[y] > thr))
    per = [met(s) for s in S]
    e = met(ens)
    print(f"{len(a.files)} seed, {len(ids)} hívás → {a.out}")
    for f, (au, r5) in zip(a.files, per):
        print(f"  {Path(f).name:<48} AUC {au:.4f} | felismerés ≤5% {r5:.1%}")
    print(f"  seedek közti szórás: AUC ±{np.std([p[0] for p in per], ddof=1):.4f} | felismerés ≤5% ±{np.std([p[1] for p in per], ddof=1):.1%}")
    print(f"  EGYÜTTES: AUC {e[0]:.4f} | felismerés ≤5% {e[1]:.1%}")


if __name__ == "__main__":
    main()
