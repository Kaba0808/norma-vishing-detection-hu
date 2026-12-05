"""Rövidítő-mintázat (shortcut) tesztek: a modell a csalás LOGIKÁJÁT tanulja, vagy a generálás STÍLUSÁT?

Négy teszt (a szakirodalomban: "annotation artifacts" / hypothesis-only baseline – Gururangan et al. 2018,
Poliak et al. 2018; kontrafaktuális adatok – Kaushik et al. 2020):

  T-A  Stílus-próba: csak tartalomfüggetlen jellemzőkből (töltelékszó, mondathossz, írásjel, funkciószavak,
       megszólalásszám) tanított osztályozó. Ha ez is jól elválasztja a csalást a valódi hívástól, akkor a generálás
       stílusa „elárulja" a címkét → a fő modell is ebből tanulhat. Cél: AUC közel 0,5.
  T-B  Csak az ügyfél (áldozat) szövege: ha a sértett mondatai elárulják a címkét, az a generálás szivárgása.
  T-C  Ikerpár-rangsor: a csalás és a vele azonos témájú, stílusú valódi ikerpárja közül a csalás kap-e magasabb
       pontszámot (a különbség a két hívás között szinte csak a normasértő kérés).
  T-D  Kontrafaktuális csere (oki teszt), csoportos 5-fold CV-ben, a teszt-foldon belüli donorokkal:
       – csalásból KIVESSZÜK az ártalmas kéréseket (ártalmatlan kérésre cseréljük) → a riasztásnak csökkennie kell;
       – valódi hívásba BETESZÜNK egy ártalmas kérést (egy ártalmatlan kérés helyére) → a riasztásnak nőnie kell.
       Ha a modell stílust tanult volna, a csere alig hatna (a hívás többi része változatlan).

Használat:
    py scripts/shortcut_tests.py --scores results/scores_policy_hubT_hubQ_asr_grp.json
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402
import train_policy  # noqa: E402
from train_policy import PolicyDetector  # noqa: E402
from groups import cv_split, dialog_group  # noqa: E402

HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}
FILLER = re.compile(r"\b(ö+|hát|szóval|figyelj(en)?|várj(on)?|pillanat|ugye|na|izé|nézze|nézd)\b", re.I)
FUNC = ("a az egy és hogy is nem de meg csak már még ha mert akkor igen jó hát szóval ugye na is vagy mint "
        "most itt ott ez azt ezt én ön maga te mi ők neki nekem nincs van lesz volt kell lehet tudja tudom "
        "persze rendben köszönöm kérem bocsánat jaj ó oké értem").split()


def y_of(ds):
    return np.array([d["label"] == "scam" for d in ds], dtype=int)


def boot_auc(y, s, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    a = roc_auc_score(y, s)
    bs = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() != y[i].max():
            bs.append(roc_auc_score(y[i], s[i]))
    return a, np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def oof(dialogs, featurize, model_fn):
    y = y_of(dialogs)
    s = np.zeros(len(dialogs))
    for tr, te in cv_split(dialogs, 5, 42, True):
        X_tr = featurize([dialogs[i] for i in tr], fit=True)
        X_te = featurize([dialogs[i] for i in te], fit=False)
        m = model_fn().fit(X_tr, y[tr])
        s[te] = m.predict_proba(X_te)[:, 1]
    return boot_auc(y, s)


def style_feats(ds, fit=False):
    rows = []
    for d in ds:
        r = [t["text"] for t in d["turns"] if t["speaker"] == "remote"]
        u = [t["text"] for t in d["turns"] if t["speaker"] != "remote"]
        allw = " ".join(r + u).lower()
        words = re.findall(r"\w+", allw)
        nw = max(len(words), 1)
        f = [len(d["turns"]), np.mean([len(x.split()) for x in r] or [0]), np.mean([len(x.split()) for x in u] or [0]),
             sum(len(FILLER.findall(x)) for x in r) / max(len(r), 1), sum(len(FILLER.findall(x)) for x in u) / max(len(u), 1),
             sum(x.count("?") for x in r) / max(len(r), 1), sum(x.count("!") for x in r) / max(len(r), 1),
             sum(x.count(",") for x in r) / max(len(r), 1), np.mean([len(w) for w in words] or [0])]
        f += [words.count(w) / nw for w in FUNC]
        rows.append(f)
    return np.array(rows, dtype=float)


_vec = {}


def user_text(ds, fit=False):
    txt = [" ".join(t["text"] for t in d["turns"] if t["speaker"] != "remote") for d in ds]
    if fit:
        _vec["u"] = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        return _vec["u"].fit_transform(txt)
    return _vec["u"].transform(txt)


def twin_test(dialogs, scores):
    by = defaultdict(list)
    for d in dialogs:
        if d["id"] in scores:
            by[dialog_group(d)].append(d)
    wins, n = 0, 0
    for g, ds in by.items():
        sc = [d for d in ds if d["label"] == "scam"]
        lg = [d for d in ds if d["label"] == "legit"]
        if len(sc) == 1 and len(lg) == 1:
            n += 1
            wins += max(scores[sc[0]["id"]]) > max(scores[lg[0]["id"]])
    return wins, n


def counterfactual(dialogs, seed=0):
    rng = random.Random(seed)
    train_policy.GROUP = True
    res = {k: [] for k in ("scam_orig", "scam_cf", "legit_orig", "legit_cf")}
    changed = {"scam": 0, "legit": 0}
    for tr, te in cv_split(dialogs, 5, 42, True):
        det = PolicyDetector(seed=seed).fit([dialogs[i] for i in tr])
        test = [dialogs[i] for i in te]
        harmless_pool = [t for d in test if d["label"] == "legit" for t in d["turns"] if t.get("request_type") in HARMLESS]
        harmful_pool = [t for d in test if d["label"] == "scam" for t in d["turns"]
                        if t.get("request_type") and t["request_type"] not in HARMLESS]
        for d in test:
            s0 = float(det.score(d)[0].max())
            d2 = json.loads(json.dumps(d))
            if d["label"] == "scam":
                idx = [k for k, t in enumerate(d2["turns"]) if t.get("request_type") and t["request_type"] not in HARMLESS]
                for k in idx:
                    don = rng.choice(harmless_pool)
                    d2["turns"][k]["text"] = don["text"]
                changed["scam"] += bool(idx)
                res["scam_orig"].append(s0)
                res["scam_cf"].append(float(det.score(d2)[0].max()))
            else:
                idx = [k for k, t in enumerate(d2["turns"]) if t.get("request_type") in HARMLESS]
                if not idx:     # nincs kérés: a hívó 2. megszólalása helyére
                    rem = [k for k, t in enumerate(d2["turns"]) if t["speaker"] == "remote"]
                    idx = [rem[min(1, len(rem) - 1)]]
                k = idx[0]
                d2["turns"][k]["text"] = rng.choice(harmful_pool)["text"]
                changed["legit"] += 1
                res["legit_orig"].append(s0)
                res["legit_cf"].append(float(det.score(d2)[0].max()))
    return {k: np.array(v) for k, v in res.items()}, changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", nargs="*", default=[])
    ap.add_argument("--skip-cf", action="store_true")
    args = ap.parse_args()
    dialogs = apply_asr(load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl")), str(ROOT / "data" / "asr" / "*.jsonl"))
    print(f"{len(dialogs)} hívás (gépi átirat), csoportos 5-fold CV\n")

    a = oof(dialogs, style_feats, lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000)))
    print(f"T-A stílus-próba (töltelék, hossz, írásjel, {len(FUNC)} funkciószó; tartalomszó nélkül): AUC {a[0]:.3f} [{a[1]:.3f}–{a[2]:.3f}]")
    b = oof(dialogs, user_text, lambda: LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced"))
    print(f"T-B csak az ügyfél (áldozat) mondatai, TF-IDF: AUC {b[0]:.3f} [{b[1]:.3f}–{b[2]:.3f}]")

    for p in args.scores:
        sc = json.loads(Path(p).read_text(encoding="utf-8"))
        w, n = twin_test(dialogs, sc)
        print(f"T-C ikerpár-rangsor ({Path(p).name}): a csalás pontszáma magasabb {w}/{n} párban = {w / n:.1%}")

    if not args.skip_cf:
        r, ch = counterfactual(dialogs)
        lg = np.sort(r["legit_orig"])
        thr = np.quantile(lg, 0.95)
        print(f"\nT-D kontrafaktuális csere (TF-IDF 1. lépcső, küszöb = az eredeti valódi hívások 5%-os szintje: {thr:.3f})")
        print(f"   csalás, eredeti:                         riasztás {np.mean(r['scam_orig'] > thr):.1%} | medián p {np.median(r['scam_orig']):.3f}")
        print(f"   csalás, ártalmas kérés kicserélve ({ch['scam']}):   riasztás {np.mean(r['scam_cf'] > thr):.1%} | medián p {np.median(r['scam_cf']):.3f}")
        print(f"   valódi, eredeti:                         riasztás {np.mean(r['legit_orig'] > thr):.1%} | medián p {np.median(r['legit_orig']):.3f}")
        print(f"   valódi, ártalmas kérés beillesztve ({ch['legit']}): riasztás {np.mean(r['legit_cf'] > thr):.1%} | medián p {np.median(r['legit_cf']):.3f}")
        out = ROOT / "results" / "shortcut_tests.json"
        out.write_text(json.dumps({"style_auc": a, "user_auc": b, "cf": {k: v.tolist() for k, v in r.items()}, "thr": thr}), encoding="utf-8")


if __name__ == "__main__":
    main()
