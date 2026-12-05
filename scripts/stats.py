"""Statisztikai segédfüggvények a kiértékeléshez (forrásokkal).

- bootstrap_ci: rétegzett bootstrap 95%-os CI az AUC-ra és a rögzített téves riasztás melletti felismerésre
  (Dror et al. 2018, ACL: az NLP-eredményeknél a szignifikancia-vizsgálat gyakran elmarad).
- paired_bootstrap: két rendszer különbsége UGYANAZON hívásokon (páros) – „p-érték” a javulásra.
- wilson: arány konfidenciaintervalluma kis mintára (pl. 20 elmaradt / 200 csalás).
- n_for_margin: hány teszthívás kell, hogy egy arányt ±E pontossággal mérjünk: n = z²·p(1−p)/E².
- f_latency: késleltetéssel súlyozott F1 (Sadeque et al. 2018, a CLEF eRisk korai felismerési mérőszáma),
  a kritikus megszólaláshoz mért késésre igazítva.
- power_law_fit: tanulási görbe inverz hatványfüggvénnyel, hiba(n) = a·n^(−b) (Figueroa et al. 2012).
- norm_groups: kéréstípusok, amelyek oszlopa a normamátrixban azonos → tévesztésük nem változtat a döntésen.
"""
from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import roc_auc_score

Z95 = 1.959964


def _recall_at_fp(lm, sm, fp):
    lm = np.sort(lm)[::-1]
    k = int(np.floor(fp * len(lm)))
    thr = lm[k] if k < len(lm) else -np.inf
    return float(np.mean(sm > thr))


def _metrics(lm, sm):
    y = np.r_[np.zeros(len(lm)), np.ones(len(sm))]
    return {"AUC": roc_auc_score(y, np.r_[lm, sm]),
            "felismerés ≤5% téves": _recall_at_fp(lm, sm, 0.05),
            "felismerés ≤10% téves": _recall_at_fp(lm, sm, 0.10)}


def _split(dialogs, scores):
    lm = np.array([scores[d["id"]].max() for d in dialogs if d["label"] == "legit"])
    sm = np.array([scores[d["id"]].max() for d in dialogs if d["label"] == "scam"])
    return lm, sm


def bootstrap_ci(dialogs, scores, n_boot=2000, seed=0):
    lm, sm = _split(dialogs, scores)
    base = _metrics(lm, sm)
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in base}
    for _ in range(n_boot):
        m = _metrics(lm[rng.integers(0, len(lm), len(lm))], sm[rng.integers(0, len(sm), len(sm))])
        for k, v in m.items():
            acc[k].append(v)
    return {k: (base[k], float(np.percentile(acc[k], 2.5)), float(np.percentile(acc[k], 97.5))) for k in base}


def paired_bootstrap(dialogs, scores_a, scores_b, n_boot=2000, seed=0):
    """B − A különbség és annak valószínűsége, hogy B nem jobb (egyoldali p)."""
    la, sa = _split(dialogs, scores_a)
    lb, sb = _split(dialogs, scores_b)
    base = {k: _metrics(lb, sb)[k] - _metrics(la, sa)[k] for k in _metrics(la, sa)}
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in base}
    for _ in range(n_boot):
        il, is_ = rng.integers(0, len(la), len(la)), rng.integers(0, len(sa), len(sa))
        ma, mb = _metrics(la[il], sa[is_]), _metrics(lb[il], sb[is_])
        for k in base:
            acc[k].append(mb[k] - ma[k])
    return {k: (base[k], float(np.percentile(acc[k], 2.5)), float(np.percentile(acc[k], 97.5)),
                float(np.mean(np.array(acc[k]) <= 0))) for k in base}


def wilson(k, n, z=Z95):
    if n == 0:
        return (0.0, 0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, c - h), min(1.0, c + h)


def n_for_margin(p, margin, z=Z95):
    return math.ceil(z * z * p * (1 - p) / margin ** 2)


def f_latency(dialogs, scores, thr, half_delay=4):
    """F1 × sebesség; büntetés a kritikus megszólalás UTÁNI késésre: P(d) = −1 + 2/(1+e^(−p·d)), P(half)=0,5."""
    p = math.log(3) / half_delay
    tp = fp = fn = 0
    pen = []
    for d in dialogs:
        hit = np.nonzero(scores[d["id"]] > thr)[0]
        if d["label"] == "scam":
            if len(hit):
                tp += 1
                delay = max(0, int(hit[0]) - int(d.get("critical_turn") or hit[0]))
                pen.append(-1 + 2 / (1 + math.exp(-p * delay)))
            else:
                fn += 1
        elif len(hit):
            fp += 1
    f1 = 2 * tp / max(1, 2 * tp + fp + fn)
    speed = 1 - float(np.median(pen)) if pen else 0.0
    return f1 * speed, f1, speed


def power_law_fit(ns, errs):
    """hiba(n) = a·n^(−b), log-lineáris illesztés. Visszaad: a, b, és egy előrejelző függvény."""
    ns, errs = np.asarray(ns, float), np.clip(np.asarray(errs, float), 1e-6, None)
    b, la = np.polyfit(np.log(ns), np.log(errs), 1)
    a, b = math.exp(la), -b
    return a, b, (lambda n: a * np.asarray(n, float) ** (-b))


def norm_groups(M, rtypes):
    """Azonos normaoszlopú kéréstípusok egy csoportba (a 2. lépcső szempontjából felcserélhetők)."""
    cols, out = {}, {}
    for j, t in enumerate(rtypes):
        key = tuple(np.round(M[:, j], 3))
        if key not in cols:
            cols[key] = ("ártalmatlan" if max(key) == 0 else "mindig tilos" if min(key) == 1 else t)
        out[t] = cols[key]
    return out


# ---------------------------------------------------------------- 24-es doksi: pontos statisztikai definíciók
# Elsődleges bizonytalanság-becslés: CSOPORTOS (cluster) bootstrap az ikerpár-csoportokon (groups.dialog_group).
# Indok: egy csalás és az ikerpárja nem független minta; a hívásonkénti újramintavétel alulbecsüli a szórást.
# Minden replikátumban a küszöb (5%/10% téves riasztás) a replikátum valódi hívásaiból újraszámolódik.

def _groups(dialogs):
    import sys as _s
    from pathlib import Path as _P
    _s.path.insert(0, str(_P(__file__).resolve().parent))
    from groups import dialog_group
    g = {}
    for d in dialogs:
        g.setdefault(dialog_group(d), []).append(d)
    return list(g.values())


def _metrics_from(ds, scores):
    lm, sm = _split(ds, scores)
    return _metrics(lm, sm)


def cluster_bootstrap_ci(dialogs, scores, n_boot=2000, seed=0, alpha=0.05):
    G = _groups(dialogs)
    base = _metrics_from(dialogs, scores)
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in base}
    for _ in range(n_boot):
        ds = [d for j in rng.integers(0, len(G), len(G)) for d in G[j]]
        if len({d["label"] for d in ds}) < 2:
            continue
        for k, v in _metrics_from(ds, scores).items():
            acc[k].append(v)
    q = (100 * alpha / 2, 100 * (1 - alpha / 2))
    return {k: (base[k], float(np.percentile(acc[k], q[0])), float(np.percentile(acc[k], q[1]))) for k in base}


def cluster_paired_bootstrap(dialogs, scores_a, scores_b, n_boot=2000, seed=0, alpha=0.05):
    """Δ = B − A ugyanazon hívásokon; (Δ, CI alsó, CI felső, egyoldali p = P*(Δ ≤ 0))."""
    G = _groups(dialogs)
    ma, mb = _metrics_from(dialogs, scores_a), _metrics_from(dialogs, scores_b)
    base = {k: mb[k] - ma[k] for k in ma}
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in base}
    for _ in range(n_boot):
        ds = [d for j in rng.integers(0, len(G), len(G)) for d in G[j]]
        if len({d["label"] for d in ds}) < 2:
            continue
        a, b = _metrics_from(ds, scores_a), _metrics_from(ds, scores_b)
        for k in base:
            acc[k].append(b[k] - a[k])
    q = (100 * alpha / 2, 100 * (1 - alpha / 2))
    return {k: (base[k], float(np.percentile(acc[k], q[0])), float(np.percentile(acc[k], q[1])),
                float(np.mean(np.array(acc[k]) <= 0))) for k in base}


def holm(pvals: dict, alpha=0.05) -> dict:
    """Holm–Bonferroni: {név: (p, korrigált p, elutasítva?)} – a családon belüli hibaarány ≤ alpha."""
    items = sorted(pvals.items(), key=lambda x: x[1])
    m, out, running = len(items), {}, 0.0
    for r, (k, p) in enumerate(items):
        adj = min(1.0, max(running, (m - r) * p))
        running = adj
        out[k] = (p, adj, adj <= alpha)
    return out


def gate(point, lo, hi, thr, better="low"):
    """Négyállapotú kapu egy küszöbre, a 95%-os CI-vel:
       PASS   – a teljes CI a jó oldalon van;            PASS~ – a pontbecslés jó, de a CI átnyúlik a küszöbön;
       WARN   – a pontbecslés rossz, de a CI átnyúlik;   FAIL  – a teljes CI a rossz oldalon van."""
    good = (lambda x: x <= thr) if better == "low" else (lambda x: x >= thr)
    if good(lo) and good(hi):
        return "PASS"
    if not good(lo) and not good(hi):
        return "FAIL"
    return "PASS~" if good(point) else "WARN"


def noninferior(delta_lo, margin):
    """Nem-rosszabbság: a Δ = új − régi 95%-os CI alsó határa > −margin  (pl. AUC: 0,01; felismerés: 0,03)."""
    return "PASS" if delta_lo > -margin else "FAIL"


def equivalent(dialogs, scores_a, scores_b, margin, n_boot=2000, seed=0, metric="AUC"):
    """TOST-ekvivalencia: a Δ 90%-os csoportos bootstrap CI-je teljesen a [−margin, +margin] sávban."""
    r = cluster_paired_bootstrap(dialogs, scores_a, scores_b, n_boot, seed, alpha=0.10)[metric]
    return ("PASS" if (-margin < r[1] and r[2] < margin) else "FAIL"), r
