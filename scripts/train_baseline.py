"""Alap felismerő + teljes kiértékelési keret (inkrementális, turnönkénti kockázati pontszám).

Modellek (scikit-learn, CPU-n másodpercek):
    char   – karakter n-gram (2–5) TF-IDF + logisztikus regresszió  (ASR-hibákra robusztus)
    word   – szó n-gram (1–2) TF-IDF + logisztikus regresszió       (összevetésnek)

Kiértékelés (dialógus szerint csoportosított 5-szörös keresztvalidáció):
    - dialógusszintű riasztás: a hívás bármely pontján p >= τ
    - felismerési arány (csalás), téves riasztás (legit; külön a nehéz negatívokra)
    - KORAI FELISMERÉS: a csalások hány %-ánál jön a riasztás legkésőbb a kritikus kérés turnjében
    - idő a riasztásig (mp), ha van data/audio/meta.jsonl
    - --loso: ismeretlen csalástípus (leave-one-scenario-out)

Használat:
    py scripts/train_baseline.py                          # tiszta szöveg, char modell
    py scripts/train_baseline.py --model word
    py scripts/train_baseline.py --text asr               # ASR-átiratokon (ahol van)
    py scripts/train_baseline.py --loso                   # általánosítás új csalástípusra
"""
from __future__ import annotations

import argparse
import collections
import glob
import datetime
import sys
import os
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9)


# ---------------------------------------------------------------- adatok
def _holdout_guard(pattern: str) -> None:
    """24-es doksi, 2. pont: a holdout (holdout/ mappa) csak a végső, egyszeri kiértékelésben olvasható.
    Engedély: HUVISH_FINAL_HOLDOUT=1 környezeti változó; minden hozzáférés naplózódik (holdout/ACCESS_LOG.txt)."""
    if "holdout" not in pattern.replace("\\", "/").lower():
        return
    if os.environ.get("HUVISH_FINAL_HOLDOUT") != "1":
        raise SystemExit("HOLDOUT ZÁROLVA: a holdout csak a befagyasztott modell végső kiértékelésére nyitható meg "
                         "(HUVISH_FINAL_HOLDOUT=1). Fejlesztés közben NE használd.")
    log = ROOT / "holdout" / "ACCESS_LOG.txt"
    log.parent.mkdir(exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')}\t{pattern}\t{' '.join(sys.argv)}\n")


def load_dialogs(pattern: str) -> list[dict]:
    _holdout_guard(pattern)
    out = []
    for f in sorted(glob.glob(pattern)):
        out += [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def apply_asr(dialogs: list[dict], asr_pattern: str) -> list[dict]:
    asr = {}
    for f in glob.glob(asr_pattern):
        for l in Path(f).read_text(encoding="utf-8").splitlines():
            if l.strip():
                a = json.loads(l)
                asr[a["id"]] = {t["i"]: t["asr_text"] for t in a["turns"]}
    kept = []
    for d in dialogs:
        if d["id"] in asr:
            d = json.loads(json.dumps(d))
            for t in d["turns"]:
                t["text"] = asr[d["id"]].get(t["i"], t["text"])
            kept.append(d)
    return kept


def load_timing() -> dict[str, list[float]]:
    p = ROOT / "data" / "audio" / "meta.jsonl"
    if not p.exists():
        return {}
    timing = {}
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.strip():
            m = json.loads(l)
            timing[m["id"]] = [s["end"] for s in m["segments"]]
    return timing


def prefix_texts(d: dict, speaker_tags: bool) -> list[str]:
    acc, out = [], []
    for t in d["turns"]:
        acc.append((("H: " if t["speaker"] == "remote" else "F: ") if speaker_tags else "") + t["text"])
        out.append(" ".join(acc))
    return out


def build_model(kind: str):
    if kind == "char":
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2, lowercase=True)
    else:
        vec = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=2, lowercase=True)
    return make_pipeline(vec, LogisticRegression(C=4.0, class_weight="balanced", max_iter=2000))


def train(dialogs: list[dict], kind: str, speaker_tags: bool):
    X, y = [], []
    for d in dialogs:
        for txt in prefix_texts(d, speaker_tags):
            X.append(txt)
            y.append(1 if d["label"] == "scam" else 0)
    model = build_model(kind)
    model.fit(X, y)
    return model


def score_dialogs(model, dialogs: list[dict], speaker_tags: bool) -> dict[str, np.ndarray]:
    return {d["id"]: model.predict_proba(prefix_texts(d, speaker_tags))[:, 1] for d in dialogs}


# ---------------------------------------------------------------- metrikák
def evaluate(dialogs: list[dict], scores: dict[str, np.ndarray], hard: set[str], timing: dict) -> dict:
    res = {"n_scam": 0, "n_legit": 0, "auc": None, "by_tau": {}}
    y = np.array([1 if d["label"] == "scam" else 0 for d in dialogs])
    mx = np.array([scores[d["id"]].max() for d in dialogs])
    res["n_scam"], res["n_legit"] = int(y.sum()), int((1 - y).sum())
    if 0 < y.sum() < len(y):
        res["auc"] = round(float(roc_auc_score(y, mx)), 3)
    for tau in THRESHOLDS:
        det = early = 0
        lead_turns, alert_sec, lead_sec = [], [], []
        fp = fp_hard = n_hard = 0
        for d in dialogs:
            s = scores[d["id"]]
            hit = np.nonzero(s >= tau)[0]
            first = int(hit[0]) if len(hit) else None
            if d["label"] == "scam":
                if first is not None:
                    det += 1
                    crit = d["critical_turn"]
                    early += first <= crit
                    lead_turns.append(crit - first)
                    if d["id"] in timing and first < len(timing[d["id"]]):
                        alert_sec.append(timing[d["id"]][first])
                        if crit is not None and crit < len(timing[d["id"]]):   # + = ennyi mp-cel a káros kérés VÉGE előtt
                            lead_sec.append(timing[d["id"]][crit] - timing[d["id"]][first])
            else:
                is_hard = d["scenario"] in hard
                n_hard += is_hard
                if first is not None:
                    fp += 1
                    fp_hard += is_hard
        ns, nl = max(1, res["n_scam"]), max(1, res["n_legit"])
        res["by_tau"][tau] = {
            "felismeres": round(det / ns, 3),
            "korai_felismeres": round(early / ns, 3),           # a csalások hány %-a: riasztás <= kritikus kérés
            "teves_riasztas": round(fp / nl, 3),
            "teves_riasztas_nehez": round(fp_hard / max(1, n_hard), 3),
            "elony_turn_median": float(np.median(lead_turns)) if lead_turns else None,
            "riasztas_mp_median": round(float(np.median(alert_sec)), 1) if alert_sec else None,
            "elony_mp_median": round(float(np.median(lead_sec)), 1) if lead_sec else None,
        }
    return res


def print_table(title: str, res: dict) -> None:
    print(f"\n=== {title} ===  (csalás: {res['n_scam']}, legit: {res['n_legit']}, ROC-AUC: {res['auc']})")
    print(f"{'τ':>4} | {'felismerés':>10} | {'korai (≤ krit.)':>15} | {'téves riaszt.':>13} | {'téves (nehéz)':>13} | "
          f"{'előny turn':>10} | {'riasztás mp':>11} | {'előny mp':>8}")
    for tau, r in res["by_tau"].items():
        print(f"{tau:>4} | {r['felismeres']:>10.0%} | {r['korai_felismeres']:>15.0%} | {r['teves_riasztas']:>13.0%} | "
              f"{r['teves_riasztas_nehez']:>13.0%} | {str(r['elony_turn_median']):>10} | {str(r['riasztas_mp_median']):>11} | {str(r.get('elony_mp_median')):>8}")


# ---------------------------------------------------------------- fő
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="clean")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--model", choices=["char", "word"], default="char")
    ap.add_argument("--no-speaker", action="store_true", help="beszélőjelölés nélkül (kihangosított, kevert hang)")
    ap.add_argument("--loso", action="store_true", help="leave-one-scenario-out: ismeretlen csalástípus")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import yaml
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    hard = {k for k, v in tax["legit_scenarios"].items() if v.get("hard")}

    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
        print(f"ASR-átirattal rendelkező párbeszédek: {len(dialogs)}")
    timing = load_timing()
    spk = not args.no_speaker
    title_base = f"{args.model} | szöveg: {args.text} | beszélőjelölés: {'igen' if spk else 'nem'}"

    if not args.loso:
        y = np.array([1 if d["label"] == "scam" else 0 for d in dialogs])
        k = min(args.folds, int(min(y.sum(), (1 - y).sum())))
        skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=args.seed)
        scores = {}
        for tr, te in skf.split(np.zeros(len(y)), y):
            model = train([dialogs[i] for i in tr], args.model, spk)
            scores.update(score_dialogs(model, [dialogs[i] for i in te], spk))
        res = evaluate(dialogs, scores, hard, timing)
        print_table(f"{k}-szeres keresztvalidáció – {title_base}", res)
        # hibás esetek listája τ=0.7-en
        print("\nHibák τ=0.7-en:")
        for d in dialogs:
            s = scores[d["id"]]
            alarm = bool((s >= 0.7).any())
            if alarm != (d["label"] == "scam"):
                kind = "ELMARADT riasztás" if d["label"] == "scam" else "TÉVES riasztás"
                print(f"  {kind:<18} {d['id']:<20} max p={s.max():.2f}")
        out = {"setting": title_base, "cv": res}
    else:
        scen = sorted({d["scenario"] for d in dialogs if d["label"] == "scam"})
        legit = [d for d in dialogs if d["label"] == "legit"]
        rng = np.random.default_rng(args.seed)
        out = {"setting": title_base, "loso": {}}
        print(f"\n=== Ismeretlen csalástípus (LOSO) – {title_base} ===")
        print(f"{'kihagyott':>9} | {'n':>3} | " + " | ".join(f"felism. τ={t}" for t in (0.5, 0.7, 0.9)) + " | korai τ=0.7")
        for s in scen:
            test_scam = [d for d in dialogs if d["scenario"] == s]
            idx = rng.permutation(len(legit))
            test_legit = [legit[i] for i in idx[: max(5, len(legit) // 5)]]
            train_set = [d for d in dialogs if d not in test_scam and d not in test_legit]
            model = train(train_set, args.model, spk)
            sc = score_dialogs(model, test_scam + test_legit, spk)
            res = evaluate(test_scam + test_legit, sc, hard, timing)
            out["loso"][s] = res
            r = res["by_tau"]
            print(f"{s:>9} | {len(test_scam):>3} | " + " | ".join(f"{r[t]['felismeres']:>12.0%}" for t in (0.5, 0.7, 0.9))
                  + f" | {r[0.7]['korai_felismeres']:>10.0%}")

    res_dir = ROOT / "results"
    res_dir.mkdir(exist_ok=True)
    name = f"baseline_{args.model}_{args.text}{'_nospk' if not spk else ''}{'_loso' if args.loso else ''}.json"
    (res_dir / name).write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\nEredmény mentve: results/{name}")


if __name__ == "__main__":
    main()
