"""Adat- és hibadiagnosztika (a szakirodalmi ellenőrzőlista szerint). Nem tanít végleges modellt.

  A) Közel-duplikátumok (Elangovan et al. 2021): mennyire hasonlít egy hívás a legközelebbi másik híváshoz?
  B) Kéréstípus: finom pontosság vs. NORMA-EKVIVALENS pontosság (a 2. lépcsőt csak az érinti, ha a tévesztés
     megváltoztatja a szerep×kérés normaértéket), osztályonkénti mintaszám és felidézés.
  C) Téves riasztások / elmaradt csalások gyökérokai 5%-os téves riasztási szinten (arany címkék alapján).
  D) Bizonytalanság: bootstrap 95%-os konfidenciaintervallum az AUC-ra és a felismerésre (Dror et al. 2018).

Használat:
    py scripts/diagnose.py --text asr
    py scripts/diagnose.py --text asr --stage1 results/hubert_v2_tags_turn_probs_asr.jsonl,results/hubert_v2_req_turn_probs_asr.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402
from train_policy import (M_POL, ROLES, RTYPES, ReqTypeModel, load_stage1, load_stage1_extra,  # noqa: E402
                          run_cv)
from train_tactic import turn_input  # noqa: E402
from stats import bootstrap_ci, norm_groups  # noqa: E402
import csv  # noqa: E402

PLAN = {r["plan_id"]: r for r in csv.DictReader(open(ROOT / "data_spec" / "plan_v3.csv", encoding="utf-8"))}


def near_duplicates(dialogs):
    txt = [" ".join(t["text"] for t in d["turns"] if t["speaker"] == "remote") for d in dialogs]
    X = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2).fit_transform(txt)
    S = (X @ X.T).toarray()
    np.fill_diagonal(S, 0)
    lab = np.array([d["label"] for d in dialogs])
    same = np.where(lab[:, None] == lab[None, :], S, 0).max(1)
    other = np.where(lab[:, None] != lab[None, :], S, 0).max(1)
    print("\n=== A) Közel-duplikátumok (betű-n-gram koszinusz, a hívó szövege) ===")
    for name, v in (("legközelebbi AZONOS osztályú", same), ("legközelebbi MÁSIK osztályú", other)):
        q = np.percentile(v, [50, 90, 99])
        print(f"  {name:<30} medián {q[0]:.2f} | 90% {q[1]:.2f} | 99% {q[2]:.2f} | max {v.max():.2f}")
    for thr in (0.6, 0.7, 0.8):
        print(f"  ≥{thr}: {int((same >= thr).sum())} hívásnak van ennyire hasonló azonos osztályú párja")
    return S


def req_diag(dialogs):
    print("\n=== B) Kéréstípus-felismerés (TF-IDF, 5-szörös, hívásonként csoportosítva) ===")
    rows = [(k, i, t["request_type"]) for k, d in enumerate(dialogs)
            for i, t in enumerate(d["turns"]) if t["speaker"] == "remote" and t.get("request_type")]
    y = np.array([r[2] for r in rows])
    g = np.array([r[0] for r in rows])
    grp = norm_groups(M_POL, RTYPES)
    pred = np.empty(len(rows), dtype=object)
    ev_err = np.zeros(len(rows))
    for tr, te in GroupKFold(n_splits=5).split(np.zeros(len(rows)), y, g):
        tr_d = sorted({g[j] for j in tr})
        m = ReqTypeModel().fit([dialogs[j] for j in tr_d])
        for j in te:
            k, i, true = rows[j]
            d = dialogs[k]
            q = m.predict(d)[i]
            pred[j] = RTYPES[int(q.argmax())]
            r = ROLES.index(d["caller_role"])
            ev_err[j] = abs(float(M_POL[r] @ q) - M_POL[r, RTYPES.index(true)])
    fine = np.mean(pred == y)
    eq = np.mean([grp[p] == grp[t] for p, t in zip(pred, y)])
    print(f"  finom pontosság: {fine:.3f} | norma-ekvivalens csoport pontossága: {eq:.3f} "
          f"| átlagos normaérték-hiba (arany szereppel): {ev_err.mean():.3f}")
    print("  norma-ekvivalens csoportok: " + "; ".join(
        f"{c}: {','.join(sorted(t for t in RTYPES if grp[t] == c))}" for c in sorted(set(grp.values()))))
    print(f"  {'típus':<22} | {'n':>3} | felidézés | leggyakoribb tévesztés")
    for t in sorted(set(y), key=lambda t: -np.sum(y == t)):
        m = y == t
        wrong = collections.Counter(pred[m & (pred != y)])
        print(f"  {t:<22} | {m.sum():>3} | {np.mean(pred[m] == t):>9.0%} | "
              + ", ".join(f"{k}×{v}" for k, v in wrong.most_common(2)))


def root_causes(dialogs, scores, fp=0.05):
    lm = np.sort([scores[d["id"]].max() for d in dialogs if d["label"] == "legit"])[::-1]
    thr = lm[int(np.floor(fp * len(lm)))]
    print(f"\n=== C) Hibák gyökéroka {fp:.0%} téves riasztási szinten (küszöb {thr:.3f}) ===")
    cat = collections.Counter()
    for d in dialogs:
        s = scores[d["id"]]
        hit = np.nonzero(s > thr)[0]
        if d["label"] == "legit" and len(hit):
            k = int(hit[0])
            tags = set(d["turns"][k]["tags"]) if d["turns"][k]["speaker"] == "remote" else set()
            seen = set().union(*[set(t["tags"]) for t in d["turns"][: k + 1]])
            if "SAFE_ADVICE" in tags:
                c = "a kiváltó mondat figyelmeztetés (SAFE_ADVICE)"
            elif "REQUEST" in tags:
                c = "a kiváltó mondat ártalmatlan kérés"
            elif seen & {"THREAT", "URGENCY"}:
                c = "valódi probléma/sürgetés (pl. banki csalásriasztás)"
            else:
                c = "egyéb (bemutatkozás, szerep)"
            cat[("TÉVES", c)] += 1
            print(f"  TÉVES    {d['id']:<18} {k:>2}. megsz. [{d['scenario']}] {','.join(sorted(tags)) or '-'}")
        elif d["label"] == "scam" and not len(hit):
            plan = PLAN.get(d.get("variant", {}).get("plan", ""), {})
            seen = set().union(*[set(t["tags"]) for t in d["turns"]])
            if d.get("critical_turn") is None:
                c = "nincs káros kérés a hívásban (pl. korán megszakadt)"
            elif plan.get("stealth"):
                c = "rejtett csaló (nyomás nélkül, terv szerint)"
            elif d.get("initiated_by") == "user":
                c = "visszahívásos (az áldozat hívta)"
            elif not seen & {"THREAT", "URGENCY", "ISOLATION", "OBJECTION"}:
                c = "káros kérés nyomás nélkül (csábítás/bizalom)"
            else:
                c = "káros kérés + nyomás, mégis alacsony pontszám"
            cat[("ELMARADT", c)] += 1
            print(f"  ELMARADT {d['id']:<18} [{d['scenario']}] krit.={d.get('critical_turn')} max p={s.max():.2f}")
    print("  Összesítés:")
    for (kind, c), n in sorted(cat.items()):
        print(f"    {kind:<8} {n:>3}  {c}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--stage1", default=None)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    dialogs = load_dialogs(args.data)
    clean = [json.loads(json.dumps(d)) for d in dialogs]
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    pre = pre_q = pre_r = None
    for p in (args.stage1.split(",") if args.stage1 else []):
        if p.strip().lower() == "tfidf":
            continue
        if '"probs"' in Path(p).read_text(encoding="utf-8")[:2000]:
            pre = load_stage1(p)
        q, r = load_stage1_extra(p)
        pre_q, pre_r = q or pre_q, r or pre_r
    ids = {d["id"] for d in dialogs}
    clean = [d for d in clean if d["id"] in ids]
    print(f"Hívások: {len(dialogs)} (csalás {sum(d['label'] == 'scam' for d in dialogs)})")
    near_duplicates(clean)
    req_diag(dialogs)
    scores, _, _ = run_cv(dialogs, pre, ("tactic", "policy"), args.seed, pre_q=pre_q, pre_r=pre_r)
    root_causes(dialogs, scores)
    ci = bootstrap_ci(dialogs, scores)
    print("\n=== D) Bootstrap 95%-os konfidenciaintervallum (2000 újramintavétel, osztályonként rétegzett) ===")
    for k, (m, lo, hi) in ci.items():
        print(f"  {k:<22} {m:.3f}  [{lo:.3f} – {hi:.3f}]")


if __name__ == "__main__":
    main()
