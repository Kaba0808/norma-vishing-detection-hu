"""Hibrid mérés a v2 (norma-tudatos) modellen: banki hívóazonosító jel (pl. K&H hívóazonosító) + tartalomelemzés.

A bank hívóazonosító szolgáltatása csak azt mondja meg, hogy a SAJÁT bank hívja-e az ügyfelet.
  * hiteles banki hívás (N01, N06, N13: a bank tényleg hív) → értesítés érkezik → riasztás elnyomva;
  * minden más hívás → nincs értesítés. Ha a hívó a tartalom alapján banknak mondja magát (szerepmodell: BANK ≥ 0,5,
    és a megszólalás tekintélyre hivatkozik: AUTH ≥ 0,5), és nem a felhasználó hívta → esély × BOOST (C) / riasztás (D).
Az ügyfél által kezdeményezett hívás (pl. visszahívás a kártyán lévő számra) nem kap emelést: a hívásirányt a telefon ismeri.
Lefedettség (c): az ügyfelek hányada, akinél a jel elérhető; a mérőszámok c-ben lineárisak.

Használat:
    py scripts/eval_hybrid_v2.py --text asr --stage1 results/hubert_v2_tags_turn_probs_asr.jsonl,results/hubert_v2_req_turn_probs_asr.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, evaluate, load_dialogs  # noqa: E402
from train_policy import (ROLES, PolicyDetector, fmt_fp, load_stage1_extra, recall_at_fp)  # noqa: E402
from train_tactic import J, load_stage1  # noqa: E402
from stats import bootstrap_ci  # noqa: E402

# A legitim hívó a felhasználó SAJÁT bankja → a bank hívóazonosítója hitelesíti (N13: a bank befektetési tanácsadója,
# a batch11-től került be; a 2026-11-21-i javításig kimaradt a halmazból).
VERIFIED_BANK_CALLS = {"N01", "N06", "N13"}
J_BANK = ROLES.index("BANK")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--stage1", default=None)
    ap.add_argument("--boost", type=float, default=4.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--group", action="store_true", help="ikerpárok ugyanabba a foldba")
    args = ap.parse_args()

    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    hard = {k for k, v in tax["legit_scenarios"].items() if v.get("hard")}
    pre, pre_q = None, None
    for path in (args.stage1.split(",") if args.stage1 else []):
        path = path.strip()
        if path.lower() == "tfidf":
            continue
        if '"probs"' in Path(path).read_text(encoding="utf-8")[:2000]:
            pre = load_stage1(path)
        q, _ = load_stage1_extra(path)
        pre_q = q or pre_q
    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    ids = pre if pre is not None else pre_q
    if ids is not None:
        dialogs = [d for d in dialogs if d["id"] in ids]

    y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
    base, claim = {}, {}
    import train_policy
    train_policy.GROUP = args.group
    from groups import cv_split
    for tr, te in cv_split(dialogs, 5, args.seed, args.group):
        det = PolicyDetector(seed=args.seed, pre=pre, pre_q=pre_q).fit([dialogs[i] for i in tr])
        for i in te:
            d = dialogs[i]
            s, P, Q, R = det.score(d)
            base[d["id"]] = s
            flag, c = False, []
            for k, t in enumerate(d["turns"]):
                if t["speaker"] == "remote" and P[k, J["AUTH"]] >= 0.5 and R[k, J_BANK] >= 0.5:
                    flag = True
                c.append(flag)
            claim[d["id"]] = np.array(c)

    def logit(p):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p))

    V = {"A": {}, "B": {}, "C": {}, "D": {}}
    for d in dialogs:
        s, c = base[d["id"]], claim[d["id"]]
        verified = d["scenario"] in VERIFIED_BANK_CALLS
        unverified = c & (not verified) & (d.get("initiated_by") != "user")
        sB = np.zeros_like(s) if verified else s
        V["A"][d["id"]] = s
        V["B"][d["id"]] = sB
        V["C"][d["id"]] = np.where(unverified, 1 / (1 + np.exp(-(logit(sB) + np.log(args.boost)))), sB)
        V["D"][d["id"]] = np.where(unverified, 1.0, sB)
    names = {"A": "csak tartalom", "B": "+ hiteles banki hívás elnyomása",
             "C": f"+ banknak mondja magát, jel nélkül: esély ×{args.boost:g}", "D": "+ banknak mondja magát, jel nélkül: riasztás"}
    (ROOT / "results").mkdir(exist_ok=True)
    print(f"\n=== Hibrid (v2): banki hívóazonosító + tartalom | szöveg: {args.text} | lefedettség 100% ===")
    out = {}
    for k, sc in V.items():
        r = evaluate(dialogs, sc, hard, {})
        r["at_fp"] = recall_at_fp(dialogs, sc, fps=(0.01, 0.02, 0.05, 0.10))
        out[k] = r
        print(f"{k} {names[k]:<52} AUC {r['auc']:.3f} | " + fmt_fp(r["at_fp"]))
        r["ci95"] = bootstrap_ci(dialogs, sc)
        print("    95% CI: " + " | ".join(f"{m} {v:.3f} [{lo:.3f}–{hi:.3f}]" for m, (v, lo, hi) in r["ci95"].items()))
        (ROOT / "results" / f"scores_hybrid{k}_{args.text}.json").write_text(
            json.dumps({i: [round(float(x), 4) for x in v] for i, v in sc.items()}), encoding="utf-8")
    print("\nTéves riasztás a valódi banki csalásmegelőző hívásokon (N01), τ=0,8:")
    n01 = [d for d in dialogs if d["scenario"] == "N01"]
    for k in V:
        print(f"  {k}: {np.mean([(V[k][d['id']] >= 0.8).any() for d in n01]):.0%}  (n={len(n01)})")
    print("\nLefedettség-függés (C, ≤5% téves mellett): m(c) = c·hibrid + (1−c)·csak tartalom")
    a, cc = out["A"]["at_fp"][0.05]["felismeres"], out["C"]["at_fp"][0.05]["felismeres"]
    for cov in (0.25, 0.5, 0.75, 1.0):
        print(f"  c = {cov:>4.0%}: felismerés {cov * cc + (1 - cov) * a:.0%}")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"hybrid_v2_{args.text}.json").write_text(
        json.dumps({"variants": names, "results": out}, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\nEredmény mentve: results/hybrid_v2_{args.text}.json")


if __name__ == "__main__":
    main()
