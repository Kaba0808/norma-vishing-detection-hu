"""Hibrid kiértékelés: banki hívóazonosító jel (pl. K&H hívóazonosító) + tartalomelemzés.

A bank hívóazonosító szolgáltatása (K&H 2026.01., OTP, Erste, Gránit) csak azt tudja megmondani,
hogy a SAJÁT bank hívja-e az ügyfelet. Ezt a jelet szimuláljuk a meglévő hívásokon:

  * „hiteles banki hívás”  – a bank valóban hív (N01 csalásmegelőzés, N06 saját tanácsadó):
    a bank rendszere értesítést küld → a riasztás elnyomható.
  * minden más hívás       – nincs értesítés. Ha a hívó a beszélgetésben banknak mondja magát
    (1. lépcső AUTH-valószínűség ≥ 0,5 ÉS a megszólalásban szerepel a „bank” szó) és a hívást
    NEM a felhasználó kezdeményezte (a telefon tudja a hívásirányt), az erős csalásjel.

Változatok:
  A  csak tartalom (a jelenlegi rendszer)
  B  A + hiteles banki hívásnál elnyomás
  C  B + „banknak mondja magát, de nincs értesítés” → esélyhányados × BOOST (puha fúzió)
  D  B + „banknak mondja magát, de nincs értesítés” → azonnali riasztás (szabály)

Lefedettség (c): az ügyfelek hányada, akinél a jel elérhető (a banknak ügyfele, appja van, a funkció
be van kapcsolva). A téves riasztás és a felismerés c-ben lineáris: m(c) = c·m(hibrid) + (1−c)·m(A).

Használat:
    py scripts/eval_hybrid.py --text asr --stage1 results/hubert_turn_probs_asr.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, evaluate, load_dialogs, load_timing  # noqa: E402
from train_tactic import TAGS, TacticDetector, load_stage1  # noqa: E402

VERIFIED_BANK_CALLS = {"N01", "N06"}          # a valódi bank kezdeményezi a hívást
BANK_RE = re.compile(r"\bbank", re.I)
J_AUTH = TAGS.index("AUTH")


def bank_claim_curve(d: dict, P: np.ndarray) -> np.ndarray:
    """Prefixenként: a hívó eddig banknak mondta-e magát (tartalomból becsülve, nem a címkékből)."""
    flag, out = False, []
    for i, t in enumerate(d["turns"]):
        if t["speaker"] == "remote" and P[i, J_AUTH] >= 0.5 and BANK_RE.search(t["text"]):
            flag = True
        out.append(flag)
    return np.array(out)


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--stage1", default=None)
    ap.add_argument("--boost", type=float, default=4.0, help="esélyhányados-szorzó a C változatban")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import yaml
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    hard = {k for k, v in tax["legit_scenarios"].items() if v.get("hard")}
    pre = load_stage1(args.stage1) if args.stage1 else None
    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    if pre is not None:
        dialogs = [d for d in dialogs if d["id"] in pre]
    try:
        timing = load_timing()
    except Exception:
        timing = {}

    # ugyanaz a felosztás, mint a train_tactic.py-ban → ugyanazok az out-of-fold pontszámok
    y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=args.seed)
    base, claim = {}, {}
    for tr, te in skf.split(np.zeros(len(y)), y):
        det = TacticDetector(seed=args.seed, pre=pre).fit([dialogs[i] for i in tr])
        for i in te:
            d = dialogs[i]
            s, P, _, _ = det.score(d)
            base[d["id"]] = s
            claim[d["id"]] = bank_claim_curve(d, P)

    variants = {"A": {}, "B": {}, "C": {}, "D": {}}
    for d in dialogs:
        s, c = base[d["id"]], claim[d["id"]]
        verified = d["scenario"] in VERIFIED_BANK_CALLS
        unverified_claim = c & (not verified) & (d.get("initiated_by") != "user")
        variants["A"][d["id"]] = s
        sB = np.zeros_like(s) if verified else s
        variants["B"][d["id"]] = sB
        boosted = 1 / (1 + np.exp(-(logit(sB) + np.log(args.boost))))
        variants["C"][d["id"]] = np.where(unverified_claim, boosted, sB)
        variants["D"][d["id"]] = np.where(unverified_claim, 1.0, sB)

    names = {"A": "csak tartalom", "B": "+ hiteles hívás elnyomása",
             "C": f"+ jel hiánya ×{args.boost:g} esély", "D": "+ jel hiánya = riasztás"}
    out = {}
    print(f"\n=== Hibrid: banki hívóazonosító + tartalom | 1. lépcső: {'huBERT' if pre else 'TF-IDF'} | "
          f"szöveg: {args.text} | c = 100% ===")
    print(f"{'változat':<30} | {'AUC':>5} | " + " | ".join(f"τ={t}: felism./téves (nehéz)" for t in (0.7, 0.8, 0.9)))
    for k, sc in variants.items():
        r = evaluate(dialogs, sc, hard, timing)
        out[k] = r
        cells = []
        for t in (0.7, 0.8, 0.9):
            b = r["by_tau"][t]
            cells.append(f"{b['felismeres']:>4.0%} / {b['teves_riasztas']:>3.0%} ({b['teves_riasztas_nehez']:>3.0%})".rjust(26))
        print(f"{k} {names[k]:<28} | {r['auc']:>5.3f} | " + " | ".join(cells))

    # a banknak kiadott csalások vs. nem banki csalások felismerése (C, τ=0.8)
    print("\nRészletek τ=0.8-on (felismerés / téves riasztás forgatókönyvenként):")
    scen = sorted({d["scenario"] for d in dialogs})
    print(f"{'forgatókönyv':<12} | {'n':>3} | {'bankként jelentkezik':>20} | " + " | ".join(f"{k:>5}" for k in variants))
    for s_ in scen:
        ds = [d for d in dialogs if d["scenario"] == s_]
        cl = np.mean([claim[d["id"]].any() for d in ds])
        rates = [np.mean([(variants[k][d["id"]] >= 0.8).any() for d in ds]) for k in variants]
        print(f"{s_:<12} | {len(ds):>3} | {cl:>20.0%} | " + " | ".join(f"{r:>5.0%}" for r in rates))

    print("\nLefedettség-függés (C változat, τ=0.8): m(c) = c·hibrid + (1−c)·csak tartalom")
    a, cc = out["A"]["by_tau"][0.8], out["C"]["by_tau"][0.8]
    for cov in (0.25, 0.5, 0.75, 1.0):
        f = cov * cc["felismeres"] + (1 - cov) * a["felismeres"]
        fp = cov * cc["teves_riasztas"] + (1 - cov) * a["teves_riasztas"]
        print(f"  c = {cov:>4.0%}: felismerés {f:.0%}, téves riasztás {fp:.0%}")

    res_dir = ROOT / "results"
    res_dir.mkdir(exist_ok=True)
    tag = "hubert_" if pre else ""
    (res_dir / f"hybrid_{tag}{args.text}.json").write_text(
        json.dumps({"boost": args.boost, "variants": names, "results": out}, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    print(f"\nEredmény mentve: results/hybrid_{tag}{args.text}.json")


if __name__ == "__main__":
    main()
