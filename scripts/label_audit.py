"""Címkezaj-audit „confident learning” elven (Northcutt, Jiang & Chuang 2021, JAIR).

Minden hívói megszólalásra out-of-fold (hívásonként 5-szörös) taktika-valószínűséget számol a TISZTA szövegen,
majd kilistázza azokat a megszólalásokat, ahol a modell nagyon magabiztosan ellentmond az arany címkének:
  - hiányzó címke gyanúja: címke = 0, de p ≥ HI (a többi hasonló mondatot így címkéztük),
  - fölösleges címke gyanúja: címke = 1, de p ≤ LO.
A lista NEM automatikus javítás: kézi átnézésre való (data/v2/label_audit.tsv). A taktikánkénti küszöb a
CL szerint az adott osztály átlagos önbizalma (per-class threshold), alsó/felső korláttal.

    py scripts/label_audit.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from sklearn.model_selection import KFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, load_dialogs  # noqa: E402
from train_tactic import TAGS, TacticModel  # noqa: E402


def main():
    dialogs = load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    P = {}
    for tr, te in KFold(5, shuffle=True, random_state=0).split(dialogs):
        m = TacticModel().fit([dialogs[i] for i in tr])
        for i in te:
            P[dialogs[i]["id"]] = m.predict_dialog(dialogs[i])[0]
    rows, gold, prob = [], [], []
    for d in dialogs:
        for i, t in enumerate(d["turns"]):
            if t["speaker"] == "remote":
                rows.append((d, i))
                gold.append([tag in t["tags"] for tag in TAGS])
                prob.append(P[d["id"]][i])
    gold, prob = np.array(gold), np.array(prob)
    out, summary = [], []
    for j, tag in enumerate(TAGS):
        thr_pos = float(np.clip(prob[gold[:, j], j].mean(), 0.6, 0.9))      # CL: osztályonkénti önbizalom-küszöb
        thr_neg = float(np.clip(prob[~gold[:, j], j].mean(), 0.05, 0.3))
        miss = np.nonzero(~gold[:, j] & (prob[:, j] >= thr_pos))[0]
        extra = np.nonzero(gold[:, j] & (prob[:, j] <= thr_neg))[0]
        summary.append((tag, int(gold[:, j].sum()), len(miss), len(extra)))
        for kind, idx in (("HIÁNYZIK?", miss), ("FÖLÖSLEGES?", extra)):
            for k in idx:
                d, i = rows[k]
                out.append([kind, tag, f"{prob[k, j]:.2f}", d["id"], i, ",".join(d["turns"][i]["tags"]),
                            d["turns"][i]["text"]])
    out.sort(key=lambda r: (r[1], r[0], -abs(float(r[2]) - 0.5)))
    path = ROOT / "data" / "v2" / "label_audit.tsv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["gyanú", "taktika", "p", "id", "i", "címkék", "szöveg"])
        w.writerows(out)
    print(f"{'taktika':<12} | címkézett | hiányzó? | fölösleges?")
    for tag, n, a, b in summary:
        print(f"{tag:<12} | {n:>9} | {a:>8} | {b:>11}")
    print(f"\nÁtnézendő lista: {path} ({len(out)} sor). Becsült címkezaj-arány: {len(out) / gold.sum():.1%} a címkékhez képest.")


if __name__ == "__main__":
    main()
