"""Kötelező riportsorok (24-es doksi 1.2 / 4. pont), hívásszintű mérőszámokkal és CSOPORTOS (ikerpár) bootstrap CI-vel.

  (a) REF-O  – a 600-ORIGINAL változat, ugyanazokkal a fold-modellekkel pontozva (scores_*_refO.json)
  (b) REF-C  – ugyanaz a 600 azonosító a mostani (javított) változatban
  (c) Δ(REF-C − REF-O) – az ADATJAVÍTÁS hatása (csoportos páros bootstrap), NEM modelljavulás
  (d) az új blokkok (batch16–25), és blokkonként külön
  (e) a teljes DEV

    py scripts/slice_eval.py results/scores_policy_hubT_hubQ_asr_grp.json
    py scripts/slice_eval.py results/scores_X.json --refo results/scores_X_refO.json   # ha nem a szokásos név

A küszöb (≤5% / ≤10% téves riasztás) szeletenként, az adott szelet valódi hívásaiból számolódik, és minden
bootstrap-replikátumban újra. Kimenet: stdout + results/slice_<scores-fájl neve>.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats import cluster_bootstrap_ci, cluster_paired_bootstrap  # noqa: E402
from train_baseline import ROOT, load_dialogs  # noqa: E402

BLOCKS = (("1. blokk (b16–18)", range(16, 19)), ("2. blokk (b19–22)", range(19, 23)), ("3. blokk (b23–25)", range(23, 26)))
KEYS = ("AUC", "felismerés ≤5% téves", "felismerés ≤10% téves")


def bno(d):
    return int(re.search(r"batch(\d+)", d["id"]).group(1))


def load_scores(p):
    return {k: np.array(v) for k, v in json.loads(Path(p).read_text(encoding="utf-8")).items()}


def fmt(ci):
    return " | ".join(f"{k} {m:.3f} [{lo:.3f}–{hi:.3f}]" for k, (m, lo, hi, *_) in ci.items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scores")
    ap.add_argument("--refo", default=None)
    ap.add_argument("--ref-dir", default=str(ROOT / "data" / "frozen" / "REF600_ORIGINAL"))
    ap.add_argument("--n-boot", type=int, default=2000)
    a = ap.parse_args()
    sc = load_scores(a.scores)
    sp = Path(a.scores)
    refo_p = Path(a.refo) if a.refo else sp.with_name(sp.stem + "_refO" + sp.suffix)
    dev = [d for d in load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl")) if d["id"] in sc]
    if not dev:
        sys.exit("A pontszámfájl azonosítói nincsenek a data/v2/raw-ban.")
    ref_ids = set((Path(a.ref_dir) / "ids.txt").read_text(encoding="utf-8").split()) if (Path(a.ref_dir) / "ids.txt").exists() \
        else {d["id"] for d in dev if bno(d) <= 15}
    out = {"scores": sp.name, "rows": {}}

    def row(key, name, ds, scores):
        if len({d["label"] for d in ds}) < 2:
            print(f"{key} {name:<24} n={len(ds):>4} | (egy osztály – kihagyva)")
            return
        ci = cluster_bootstrap_ci(ds, scores, n_boot=a.n_boot)
        n_s = sum(d["label"] == "scam" for d in ds)
        print(f"{key} {name:<24} n={len(ds):>4} ({n_s} csalás) | {fmt(ci)}")
        out["rows"][f"{key} {name}"] = {"n": len(ds), "n_scam": n_s, **{k: list(v) for k, v in ci.items()}}

    print(f"=== Kötelező riportsorok – {sp.name} (csoportos bootstrap, B={a.n_boot}) ===")
    refc = [d for d in dev if d["id"] in ref_ids]
    if refo_p.exists():
        so = load_scores(refo_p)
        # REF-O címkék a pillanatképből; a hívásszintű címke a két változatban azonos (24-es doksi 1.2/1)
        refo_d = {d["id"]: d for d in load_dialogs(str(Path(a.ref_dir) / "v2_raw" / "*.jsonl"))}
        bad = [d["id"] for d in refc if d["id"] in refo_d and refo_d[d["id"]]["label"] != d["label"]]
        if bad:
            sys.exit(f"Hívásszintű címke eltér REF-O és REF-C között: {bad[:5]} – a 24-es doksi szerint ez nem lehet.")
        both = [d for d in refc if d["id"] in so]
        if len(both) != len(refc):
            print(f"FIGYELEM: a REF-O pontszám {len(refc) - len(both)} REF-C hívásnál hiányzik – csak a közös részen számolok.")
        row("(a)", "REF-O", both, so)
        row("(b)", "REF-C", both, sc)
        dl = cluster_paired_bootstrap(both, so, sc, n_boot=a.n_boot)
        print(f"(c) {'Δ(REF-C − REF-O)':<24} n={len(both):>4} | " +
              " | ".join(f"{k} {m:+.3f} [{lo:+.3f}–{hi:+.3f}]" for k, (m, lo, hi, p) in dl.items()) +
              "   ← adatjavítás hatása, nem modelljavulás")
        out["rows"]["(c) delta"] = {k: list(v) for k, v in dl.items()}
    else:
        print(f"(a) REF-O: nincs {refo_p.name} – a futást --extra-test data/frozen/REF600_ORIGINAL kapcsolóval kell indítani.")
        row("(b)", "REF-C", refc, sc)
    new = [d for d in dev if bno(d) >= 16]
    row("(d)", "új blokkok (b16–25)", new, sc)
    for name, rng in BLOCKS:
        row("   ", name, [d for d in new if bno(d) in rng], sc)
    row("(e)", "teljes DEV", dev, sc)
    print("Megj.: a küszöb szeletenként, a szelet valódi hívásaiból; a blokkszintű sorok n≈120–160 → széles CI.")
    dst = ROOT / "results" / f"slice_{sp.stem}.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"→ {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
