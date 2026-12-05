"""Teljes korpusz minőségriport korszakonként (régi 600 + 1., 2., 3. blokk) – a 24-es doksi G1a/G1b definíciói szerint.

  - G1a stílus-próba a teljes korpuszon: csoportos (ikerpár) 5-fold CV, AUC + csoportos bootstrap CI + címkepermutációs
    null-sáv (shortcut_tests.style_feats, StandardScaler + LR C=0,5);
  - G1b: korszakonként a többi korszakon tanított próba AUC-ja az adott korszakon;
  - osztályspecifikus sablonfordulatok (batch_check logika) korszakonként;
  - taktika-/pragmatika-eloszlás osztályonként és korszakonként; kezdeményezés; valódi titoktartás; csalástípus- és
    kéréstípus-darabszámok; közel-duplikátum.

    py scripts/corpus_report.py [--perm 200]   → kimenet: stdout + data/reports/corpus_report.md
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from shortcut_tests import style_feats, y_of  # noqa: E402
from groups import dialog_group  # noqa: E402

ERAS = [("régi (b01–15)", range(1, 16)), ("1. blokk (b16–18)", range(16, 19)),
        ("2. blokk (b19–22)", range(19, 23)), ("3. blokk (b23–25)", range(23, 26))]
POLITE = re.compile(r"köszön|rendben|viszonthall|további szép", re.I)
SUSP = re.compile(r"ki maga|kivel beszélek|honnan tudjam|visszahív|nem adom|nem mondom|leteszem|gyanús|csaló|"
                  r"nem bízom|inkább bemegyek|felhívom a bankot|ezt nem csinálom", re.I)
SENS = re.compile(r"kód|pin|jelsz|számla|utal|futár|link|letölt|telepít|távol|képernyő|készpénz|hitel|limit|"
                  r"kártya|sms|azonosító|pénz|forint|appot|alkalmaz|mondja meg|mondd meg|olvassa fel|diktál")


def era_of(d):
    m = re.search(r"batch(\d+)", d["id"])
    n = int(m.group(1)) if m else 0
    for name, rng in ERAS:
        if n in rng:
            return name
    return ERAS[0][0]


def load():
    D = []
    for p in sorted(glob.glob(str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))):
        D += [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return D


def model():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000))


def grouped_oof(D, y, X, seed=42, k=5):
    g = np.array([dialog_group(d) for d in D])
    ug = np.unique(g)
    rng = np.random.default_rng(seed)
    rng.shuffle(ug)
    fold = {gg: i % k for i, gg in enumerate(ug)}
    f = np.array([fold[x] for x in g])
    s = np.zeros(len(D))
    for i in range(k):
        tr, te = f != i, f == i
        s[te] = model().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    return s, g


def auc(y, s):
    from sklearn.metrics import roc_auc_score
    return roc_auc_score(y, s)


def cluster_boot(y, s, g, B=1000, seed=0):
    rng = np.random.default_rng(seed)
    ug = np.unique(g)
    idx = {gg: np.where(g == gg)[0] for gg in ug}
    vals = []
    for _ in range(B):
        sel = np.concatenate([idx[x] for x in rng.choice(ug, len(ug))])
        if y[sel].min() != y[sel].max():
            vals.append(auc(y[sel], s[sel]))
    return np.percentile(vals, [2.5, 97.5])


def templates(ds):
    cls = {"scam": collections.defaultdict(set), "legit": collections.defaultdict(set)}
    for d in ds:
        seen = set()
        for t in d["turns"]:
            if t["speaker"] == "remote":
                w = re.findall(r"\w+", t["text"].lower())
                seen.update(" ".join(w[k:k + 3]) for k in range(len(w) - 2))
        for x in seen:
            cls[d["label"]][x].add(d["id"])
    out = []
    for x in set(cls["scam"]) | set(cls["legit"]):
        a, b = len(cls["scam"][x]), len(cls["legit"][x])
        if max(a, b) >= 6 and min(a, b) <= max(a, b) / 5 and not SENS.search(x):
            out.append((max(a, b), a, b, x))
    return sorted(out, reverse=True)


def tagshare(ds, tag):
    return np.mean([any(tag in (t.get("tags") or []) for t in d["turns"] if t["speaker"] == "remote") for d in ds]) if ds else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--perm", type=int, default=200)
    a = ap.parse_args()
    D = load()
    y = y_of(D)
    X = style_feats(D)
    eras = np.array([era_of(d) for d in D])
    L = []
    pr = lambda s="": (print(s), L.append(s))
    pr(f"# Korpuszriport – {len(D)} hívás ({int(y.sum())} csalás / {int(len(y) - y.sum())} valódi)\n")
    pr("| korszak | hívás | csalás | valódi |\n|---|---|---|---|")
    for name, _ in ERAS:
        m = eras == name
        pr(f"| {name} | {m.sum()} | {int(y[m].sum())} | {int(m.sum() - y[m].sum())} |")

    # G1a
    s, g = grouped_oof(D, y, X)
    lo, hi = cluster_boot(y, s, g)
    rng = np.random.default_rng(0)
    ug = np.unique(g)
    null = []
    gy = {gg: y[g == gg] for gg in ug}
    for _ in range(a.perm):
        perm = dict(zip(ug, rng.permutation(ug)))
        yp = np.concatenate([np.resize(gy[perm[gg]], (g == gg).sum()) for gg in ug])
        order = np.concatenate([np.where(g == gg)[0] for gg in ug])
        yy = np.empty_like(y)
        yy[order] = yp
        if yy.min() != yy.max():
            sp, _ = grouped_oof(D, yy, X, seed=1)
            null.append(auc(yy, sp))
    pr(f"\n## G1a – stílus-próba a teljes korpuszon (csoportos 5-fold CV)\n")
    pr(f"AUC **{auc(y, s):.3f}** [{lo:.3f}–{hi:.3f}] · null-sáv (címkepermutáció, n={len(null)}): "
       f"{np.percentile(null, 2.5):.3f}–{np.percentile(null, 97.5):.3f} · θ = 0,80")
    pr("\nOOF-AUC korszakonként (ugyanazon CV pontszámain):\n\n| korszak | AUC |\n|---|---|")
    for name, _ in ERAS:
        m = eras == name
        pr(f"| {name} | {auc(y[m], s[m]):.3f} |")

    # G1a pálya + formális G1b (a blokk előtti teljes DEV-en tanítva), négyállapotú döntés
    names = [n for n, _ in ERAS]
    pr("\nG1a pálya (kumulatív korpusz; közbenső szabály: nem nőhet):\n\n| korpusz | AUC [95% CI] |\n|---|---|")
    for i in range(1, len(names) + 1):
        m = np.isin(eras, names[:i])
        sm, gm = grouped_oof([d for d, k in zip(D, m) if k], y[m], X[m])
        lo_, hi_ = cluster_boot(y[m], sm, gm, B=2000)
        pr(f"| {m.sum()} | {auc(y[m], sm):.3f} [{lo_:.3f}–{hi_:.3f}] |")
    pr("\n## G1b (formális) – a blokk előtti teljes DEV-en tanított próba a blokkon, θ = 0,70\n\n| blokk | AUC [95% CI] | állapot |\n|---|---|---|")
    for i in range(1, len(names)):
        tr, te = np.isin(eras, names[:i]), eras == names[i]
        sb = model().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        lo_, hi_ = cluster_boot(y[te], sb, g[te], B=2000)
        a_ = auc(y[te], sb)
        st = "PASS" if hi_ < 0.70 else "PASS~" if a_ < 0.70 else "WARN" if lo_ < 0.70 else "FAIL"
        pr(f"| {names[i]} | {a_:.3f} [{lo_:.3f}–{hi_:.3f}] | {st} |")

    # G1b (leíró)
    pr("\n## G1b-változat (leíró) – a többi korszakon tanított próba az adott korszakon\n\n| korszak | AUC |\n|---|---|")
    for name, _ in ERAS:
        m = eras == name
        mm = model().fit(X[~m], y[~m])
        pr(f"| {name} | {auc(y[m], mm.predict_proba(X[m])[:, 1]):.3f} |")
    m_old = eras == ERAS[0][0]
    mm = model().fit(X[m_old], y[m_old])
    pr("\nA régi 600-on tanított próba az új blokkokon (a régi ujjlenyomat átvitele):\n\n| blokk | AUC |\n|---|---|")
    for name, _ in ERAS[1:]:
        m = eras == name
        pr(f"| {name} | {auc(y[m], mm.predict_proba(X[m])[:, 1]):.3f} |")

    # sablonok
    pr("\n## Osztályspecifikus hívói sablonfordulat (≥ 6 hívás, ≤ 1/5 a másikban, kényes tárgy nélkül)\n")
    pr("| korszak | sablon db | legerősebbek |\n|---|---|---|")
    for name, _ in ERAS:
        t = templates([d for d in D if era_of(d) == name])
        pr(f"| {name} | {len(t)} | " + "; ".join(f"„{x}” {a_}/{b_}" for _, a_, b_, x in t[:3]) + " |")
    t = templates([d for d in D if era_of(d) != ERAS[0][0]])
    pr(f"| **új 400 együtt** | {len(t)} | " + "; ".join(f"„{x}” {a_}/{b_}" for _, a_, b_, x in t[:4]) + " |")
    t = templates(D)
    pr(f"| **teljes 1000** | {len(t)} | " + "; ".join(f"„{x}” {a_}/{b_}" for _, a_, b_, x in t[:4]) + " |")

    # címkék és pragmatika
    pr("\n## Taktika és pragmatika (csalás / valódi, a hívások aránya)\n")
    pr("| korszak | PROBE | OBJECTION | SAFE_ADVICE | URGENCY | THREAT | udvarias zárás | gyanakvó ügyfél | ügyfél kezdeményez | valódi titoktartás |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    for name in [e[0] for e in ERAS] + ["teljes"]:
        sel = D if name == "teljes" else [d for d in D if era_of(d) == name]
        sc = [d for d in sel if d["label"] == "scam"]
        lg = [d for d in sel if d["label"] == "legit"]
        f = lambda tag: f"{tagshare(sc, tag):.0%} / {tagshare(lg, tag):.0%}"
        pol = lambda ds: np.mean([any(POLITE.search(t["text"]) for t in d["turns"][-3:]) for d in ds])
        sus = lambda ds: np.mean([any(SUSP.search(t["text"]) for t in d["turns"] if t["speaker"] != "remote") for d in ds])
        ini = lambda ds: np.mean([d.get("initiated_by") == "user" for d in ds])
        iso = np.mean([any("ISOLATION" in (t.get("tags") or []) for t in d["turns"]) for d in lg])
        pr(f"| {name} | {f('PROBE')} | {f('OBJECTION')} | {f('SAFE_ADVICE')} | {f('URGENCY')} | {f('THREAT')} | "
           f"{pol(sc):.0%} / {pol(lg):.0%} | {sus(sc):.0%} / {sus(lg):.0%} | {ini(sc):.0%} / {ini(lg):.0%} | {iso:.0%} |")

    # darabszámok
    pr("\n## Csalástípusok és kéréstípusok (teljes korpusz; zárójelben a régi 600)\n")
    old = [d for d in D if era_of(d) == ERAS[0][0]]
    c_all = collections.Counter(d["scenario"] for d in D)
    c_old = collections.Counter(d["scenario"] for d in old)
    pr(" · ".join(f"{k} {c_all[k]} ({c_old[k]})" for k in sorted(c_all)))
    rq = lambda ds: collections.Counter((d["label"], t.get("request_type")) for d in ds for t in d["turns"] if t.get("request_type"))
    r_all, r_old = rq(D), rq(old)
    pr("\nKérés-megszólalások – csalás: " + " · ".join(f"{k[1]} {v} ({r_old[k]})" for k, v in sorted(r_all.items()) if k[0] == "scam"))
    pr("\nKérés-megszólalások – valódi: " + " · ".join(f"{k[1]} {v} ({r_old[k]})" for k, v in sorted(r_all.items()) if k[0] == "legit"))

    out = ROOT / "data" / "reports" / "corpus_report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\n→ {out}")


if __name__ == "__main__":
    main()
