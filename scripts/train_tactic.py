"""Taktika-tudatos, magyarázható csalásfelismerő (kétlépcsős).

1. lépcső – turn-szintű taktikafelismerő: a hívó fél (remote) minden megszólalására megbecsli a
   manipulációs taktikák valószínűségét (AUTH, THREAT, URGENCY, ISOLATION, TRUST, PROBE, OBJECTION,
   REQUEST, SAFE_ADVICE), és REQUEST esetén a kérés típusát (utalás, kód, app ...).
   Bemenet: az adott megszólalás + az előző (felhasználói) megszólalás, karakter n-gram TF-IDF, logisztikus regresszió.

2. lépcső – kockázatbecslő: a beszélgetés eddigi részéből számolt, értelmezhető jellemzők
   (pl. „volt-e kritikus kérés tekintélyre hivatkozás után”, „titoktartás + kérés”) → logisztikus regresszió.
   Riasztáskor indoklást ad: melyik taktikák és milyen kérés váltotta ki.

Szivárgásmentes kiértékelés: a 2. lépcső tanításához az 1. lépcső kimenete belső keresztvalidációból
(out-of-fold) származik. A mérőszámok ugyanazok, mint a train_baseline.py-ban.

Használat:
    py scripts/train_tactic.py                    # tiszta szöveg
    py scripts/train_tactic.py --text asr         # ASR-átiratokon
    py scripts/train_tactic.py --loso             # ismeretlen csalástípus
    py scripts/train_tactic.py --text asr --explain 5   # 5 példa riasztás indoklással
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import (ROOT, apply_asr, evaluate, load_dialogs, load_timing,  # noqa: E402
                            print_table)

TAGS = ["AUTH", "THREAT", "URGENCY", "ISOLATION", "TRUST", "PROBE", "OBJECTION", "REQUEST", "SAFE_ADVICE"]
TAG_HU = {"AUTH": "tekintélyre hivatkozás", "THREAT": "fenyegetés/probléma", "URGENCY": "sürgetés",
          "ISOLATION": "elszigetelés/titoktartás", "TRUST": "bizalomépítés", "PROBE": "adatgyűjtés",
          "OBJECTION": "ellenvetés letörése", "REQUEST": "kritikus kérés", "SAFE_ADVICE": "biztonsági tanács"}
REQ_HU = {"TRANSFER_SAFE_ACCOUNT": "utalás 'biztonsági' számlára", "TRANSFER_OTHER": "utalás idegen számlára",
          "REMOTE_ACCESS_APP": "távoli elérést adó app telepítése", "INSTALL_APP_OTHER": "app/link telepítése",
          "CREDENTIALS": "netbanki belépési adatok", "OTP_CODE": "SMS-/jóváhagyó kód", "CARD_DATA": "kártyaadatok",
          "PIN": "PIN-kód", "LIMIT_CHANGE": "limit emelése", "CASH_HANDOVER": "készpénz átadása",
          "CRYPTO_OR_VOUCHER": "kripto/utalvány", "SCREEN_SHARE": "képernyőmegosztás/fotó",
          "NEW_ACCOUNT_OR_LOAN": "hitel/új számla"}


# ---------------------------------------------------------------- 1. lépcső
NO_USER_CTX = bool(os.environ.get("HUVISH_NO_USER_CTX"))   # abláció: az ügyfél előző mondata nélkül


def turn_input(d: dict, i: int) -> str:
    if NO_USER_CTX:
        return d["turns"][i]["text"]
    prev = d["turns"][i - 1]["text"] if i > 0 and d["turns"][i - 1]["speaker"] == "user" else ""
    return f"{d['turns'][i]['text']} || {prev}"


def remote_turns(dialogs):
    X, Y, R, idx = [], [], [], []
    for d in dialogs:
        for i, t in enumerate(d["turns"]):
            if t["speaker"] != "remote":
                continue
            X.append(turn_input(d, i))
            Y.append([1 if tag in t["tags"] else 0 for tag in TAGS])
            R.append(t.get("request_type"))
            idx.append((d["id"], i))
    return X, np.array(Y), R, idx


class TacticModel:
    def __init__(self):
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)
        self.clfs: dict[str, LogisticRegression | float] = {}
        self.req_clf = None

    def fit(self, dialogs):
        X, Y, R, _ = remote_turns(dialogs)
        Xv = self.vec.fit_transform(X)
        for j, tag in enumerate(TAGS):
            y = Y[:, j]
            if y.min() == y.max():
                self.clfs[tag] = float(y.mean())
            else:
                self.clfs[tag] = LogisticRegression(C=4.0, class_weight="balanced", max_iter=2000).fit(Xv, y)
        req_rows = [k for k, r in enumerate(R) if r]
        if len({R[k] for k in req_rows}) >= 2:
            self.req_clf = LogisticRegression(C=4.0, max_iter=2000).fit(Xv[req_rows], [R[k] for k in req_rows])
        return self

    def predict_dialog(self, d) -> tuple[np.ndarray, list[str | None]]:
        """(n_turn, n_tag) valószínűségmátrix; user turnöknél 0. + a legvalószínűbb kéréstípus turnönként."""
        P = np.zeros((len(d["turns"]), len(TAGS)))
        req = [None] * len(d["turns"])
        rows = [i for i, t in enumerate(d["turns"]) if t["speaker"] == "remote"]
        if not rows:
            return P, req
        Xv = self.vec.transform([turn_input(d, i) for i in rows])
        for j, tag in enumerate(TAGS):
            c = self.clfs[tag]
            P[rows, j] = c if isinstance(c, float) else c.predict_proba(Xv)[:, 1]
        if self.req_clf is not None:
            for i, r in zip(rows, self.req_clf.predict(Xv)):
                req[i] = r
        return P, req


# ---------------------------------------------------------------- 2. lépcső: értelmezhető jellemzők
FEATS = ["max_" + t for t in TAGS] + ["req_after_auth", "req_after_threat", "req_with_isolation",
                                       "req_with_urgency", "n_tactics", "log_turns"]
FEAT_HU = {**{"max_" + t: TAG_HU[t] for t in TAGS},
           "req_after_auth": "kérés tekintélyre hivatkozás után", "req_after_threat": "kérés fenyegetés után",
           "req_with_isolation": "kérés + titoktartás", "req_with_urgency": "kérés + sürgetés",
           "n_tactics": "taktikák száma", "log_turns": "hívás hossza"}
J = {t: k for k, t in enumerate(TAGS)}


def prefix_features(P: np.ndarray) -> np.ndarray:
    n = len(P)
    F = np.zeros((n, len(FEATS)))
    cm = np.maximum.accumulate(P, axis=0)                      # eddigi maximum taktikánként
    prev = np.vstack([np.zeros((1, P.shape[1])), cm[:-1]])     # az adott turn ELŐTTI maximum
    req = P[:, J["REQUEST"]]
    ra = np.maximum.accumulate(req * prev[:, J["AUTH"]])
    rt = np.maximum.accumulate(req * prev[:, J["THREAT"]])
    F[:, :len(TAGS)] = cm
    F[:, len(TAGS)] = ra
    F[:, len(TAGS) + 1] = rt
    F[:, len(TAGS) + 2] = cm[:, J["REQUEST"]] * cm[:, J["ISOLATION"]]
    F[:, len(TAGS) + 3] = cm[:, J["REQUEST"]] * cm[:, J["URGENCY"]]
    F[:, len(TAGS) + 4] = (cm > 0.5).sum(axis=1) / len(TAGS)
    F[:, len(TAGS) + 5] = np.log1p(np.arange(1, n + 1)) / 4
    return F


def load_stage1(path: str) -> dict[str, dict[int, np.ndarray]]:
    """Előre kiszámolt (out-of-fold) 1. lépcsős valószínűségek, pl. a train_hubert_tactics.py kimenete."""
    pre: dict[str, dict[int, np.ndarray]] = {}
    for l in Path(path).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            pre.setdefault(r["id"], {})[r["i"]] = np.array([r["probs"][t] for t in TAGS])
    return pre


class TacticDetector:
    def __init__(self, inner_folds: int = 4, seed: int = 0, pre: dict | None = None):
        self.inner_folds, self.seed, self.pre = inner_folds, seed, pre

    def _pre_P(self, d) -> np.ndarray:
        P = np.zeros((len(d["turns"]), len(TAGS)))
        for i, p in self.pre.get(d["id"], {}).items():
            P[i] = p
        return P

    def fit(self, dialogs):
        y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
        if self.pre is not None:                                   # 1. lépcső előre kiszámolva (OOF)
            Fs, ys = [], []
            for d, yi in zip(dialogs, y):
                F = prefix_features(self._pre_P(d))
                Fs.append(F)
                ys += [yi] * len(F)
            self.risk = LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000).fit(np.vstack(Fs), ys)
            self.tactics = TacticModel().fit(dialogs)                # csak a kéréstípushoz (indoklás)
            return self
        k = max(2, min(self.inner_folds, int(min(y.sum(), (1 - y).sum()))))
        skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=self.seed)
        Fs, ys = [], []
        for tr, te in skf.split(np.zeros(len(y)), y):                 # out-of-fold 1. lépcső
            tm = TacticModel().fit([dialogs[i] for i in tr])
            for i in te:
                P, _ = tm.predict_dialog(dialogs[i])
                F = prefix_features(P)
                Fs.append(F)
                ys += [y[i]] * len(F)
        self.risk = LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000).fit(np.vstack(Fs), ys)
        self.tactics = TacticModel().fit(dialogs)                       # végleges 1. lépcső az összes adaton
        return self

    def score(self, d):
        P, req = self.tactics.predict_dialog(d)
        if self.pre is not None:
            P = self._pre_P(d)
        F = prefix_features(P)
        return self.risk.predict_proba(F)[:, 1], P, req, F

    def explain(self, d, tau: float) -> str:
        s, P, req, F = self.score(d)
        hit = np.nonzero(s >= tau)[0]
        if not len(hit):
            return f"nincs riasztás (max p={s.max():.2f})"
        k = int(hit[0])
        seen = P[: k + 1].max(axis=0)                          # az eddig ténylegesen észlelt taktikák
        w = dict(zip(FEATS, self.risk.coef_[0]))
        detected = [t for t in TAGS if seen[J[t]] >= 0.5 and t != "SAFE_ADVICE"]
        detected.sort(key=lambda t: -w["max_" + t] * seen[J[t]])
        top = [TAG_HU[t] for t in detected[:4]] or ["általános kockázati mintázat"]
        rtype = None
        for i in range(k, -1, -1):
            if P[i, J["REQUEST"]] > 0.5 and req[i]:
                rtype = REQ_HU.get(req[i], req[i])
                break
        msg = f"RIASZTÁS a {k}. megszólalásnál (p={s[k]:.2f}): " + ", ".join(top)
        return msg + (f" | kérés típusa: {rtype}" if rtype else "")


# ---------------------------------------------------------------- fő
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="clean")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--loso", action="store_true")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--explain", type=int, default=0, help="ennyi példa indoklást ír ki (τ=0.7)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stage1", default=None, help="előre kiszámolt 1. lépcső (pl. results/hubert_turn_probs_asr.jsonl)")
    args = ap.parse_args()
    pre = load_stage1(args.stage1) if args.stage1 else None

    import yaml
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    hard = {k for k, v in tax["legit_scenarios"].items() if v.get("hard")}
    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    if pre is not None:
        missing = [d["id"] for d in dialogs if d["id"] not in pre]
        if missing:
            print(f"FIGYELEM: {len(missing)} hívásra nincs 1. lépcsős eredmény a --stage1 fájlban "
                  f"(pl. {missing[0]}). Ha a huBERT még fut, várd meg a végét! Ezeket most kihagyom.")
            dialogs = [d for d in dialogs if d["id"] in pre]
    timing = load_timing()
    title = f"taktika-tudatos | 1. lépcső: {'huBERT' if pre else 'TF-IDF'} | szöveg: {args.text}"
    res_dir = ROOT / "results"
    res_dir.mkdir(exist_ok=True)

    if args.loso:
        scen = sorted({d["scenario"] for d in dialogs if d["label"] == "scam"})
        legit = [d for d in dialogs if d["label"] == "legit"]
        rng = np.random.default_rng(args.seed)
        out = {}
        print(f"\n=== Ismeretlen csalástípus (LOSO) – {title} ===")
        print(f"{'kihagyott':>9} | {'n':>3} | " + " | ".join(f"felism. τ={t}" for t in (0.5, 0.7, 0.9)) + " | korai τ=0.7")
        for s in scen:
            test_scam = [d for d in dialogs if d["scenario"] == s]
            idx = rng.permutation(len(legit))
            test_legit = [legit[i] for i in idx[: max(5, len(legit) // 5)]]
            tr = [d for d in dialogs if d not in test_scam and d not in test_legit]
            det = TacticDetector(seed=args.seed, pre=pre).fit(tr)
            sc = {d["id"]: det.score(d)[0] for d in test_scam + test_legit}
            res = evaluate(test_scam + test_legit, sc, hard, timing)
            out[s] = res
            r = res["by_tau"]
            print(f"{s:>9} | {len(test_scam):>3} | " + " | ".join(f"{r[t]['felismeres']:>12.0%}" for t in (0.5, 0.7, 0.9))
                  + f" | {r[0.7]['korai_felismeres']:>10.0%}")
        (res_dir / f"tactic_{'hubert_' if pre else ''}{args.text}_loso.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=args.seed)
    scores, explanations, tag_true, tag_pred = {}, [], [], []
    for tr, te in skf.split(np.zeros(len(y)), y):
        det = TacticDetector(seed=args.seed, pre=pre).fit([dialogs[i] for i in tr])
        for i in te:
            d = dialogs[i]
            s, P, _, _ = det.score(d)
            scores[d["id"]] = s
            for k, t in enumerate(d["turns"]):
                if t["speaker"] == "remote":
                    tag_true.append([tag in t["tags"] for tag in TAGS])
                    tag_pred.append(P[k] >= 0.5)
            explanations.append((d, det.explain(d, 0.7)))
    res = evaluate(dialogs, scores, hard, timing)
    print_table(f"{args.folds}-szeres keresztvalidáció – {title}", res)

    # 1. lépcső minősége taktikánként
    T, Pp = np.array(tag_true), np.array(tag_pred)
    print("\nTaktikafelismerés (turn-szint, F1):")
    for j, tag in enumerate(TAGS):
        tp = int((T[:, j] & Pp[:, j]).sum())
        prec = tp / max(1, Pp[:, j].sum())
        rec = tp / max(1, T[:, j].sum())
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        print(f"  {tag:<12} F1 {f1:.2f}  (pontosság {prec:.2f}, felidézés {rec:.2f}, n={int(T[:, j].sum())})")

    print("\nHibák τ=0.7-en:")
    for d, ex in explanations:
        alarm = ex.startswith("RIASZTÁS")
        if alarm != (d["label"] == "scam"):
            print(f"  {'ELMARADT' if d['label'] == 'scam' else 'TÉVES':<8} {d['id']:<18} {ex}")
    if args.explain:
        print(f"\nPélda indoklások (τ=0.7):")
        shown = 0
        for d, ex in explanations:
            if d["label"] == "scam" and ex.startswith("RIASZTÁS"):
                print(f"  {d['id']:<18} (kritikus kérés: {d['critical_turn']}. megsz.) {ex}")
                shown += 1
                if shown >= args.explain:
                    break
    tag = "hubert_" if pre else ""
    (res_dir / f"tactic_{tag}{args.text}.json").write_text(json.dumps({"setting": title, "cv": res}, ensure_ascii=False,
                                                                  indent=2, default=str), encoding="utf-8")
    print(f"\nEredmény mentve: results/tactic_{tag}{args.text}.json")


if __name__ == "__main__":
    main()
