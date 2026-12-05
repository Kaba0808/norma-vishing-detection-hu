"""Kijátszási (adverzariális) teszt: mennyit romlik a felismerés, ha a csaló kerüli a tipikus kulcsszavakat?

Tesztkészlet: data/adv/*.jsonl – 30 csalóhívás átfogalmazva (ugyanaz a szerkezet és címkék, kulcsszavak nélkül).
Minden modell a többi hívásból tanul (data/raw mínusz a 30 eredeti), és ugyanazt a 30 csalást kapja
EREDETI és ÁTFOGALMAZOTT formában. Az esés mutatja, mennyire kulcsszófüggő a modell.

Modellek:
    char      – egylépcsős karakter n-gram baseline
    tfidf     – taktika-tudatos, TF-IDF 1. lépcső
    hubert    – taktika-tudatos, huBERT 1. lépcső (ha van results/hubert_adv_probs_<text>.jsonl és
                results/hubert_turn_probs_<text>.jsonl; előbbit a train_hubert_tactics.py --holdout készíti)

Használat:
    py scripts/eval_adversarial.py                  # tiszta szöveg
    py scripts/eval_adversarial.py --text asr       # ASR-átiraton (előbb make_audio + run_asr a data/adv-ra)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs, score_dialogs, train  # noqa: E402
from train_tactic import TacticDetector, load_stage1  # noqa: E402

TAUS = (0.5, 0.7, 0.9)


def summarize(dialogs, scores):
    out = {"n": len(dialogs), "max_score_atlag": round(float(np.mean([scores[d["id"]].max() for d in dialogs])), 3)}
    for t in TAUS:
        det = early = 0
        for d in dialogs:
            hit = np.nonzero(scores[d["id"]] >= t)[0]
            if len(hit):
                det += 1
                early += int(hit[0]) <= d["critical_turn"]
        out[f"felismeres_{t}"] = round(det / len(dialogs), 3)
        out[f"korai_{t}"] = round(early / len(dialogs), 3)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", choices=["clean", "asr"], default="clean")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    raw = load_dialogs(str(ROOT / "data" / "raw" / "*.jsonl"))
    adv = load_dialogs(str(ROOT / "data" / "adv" / "*.jsonl"))
    if args.text == "asr":
        raw, adv = apply_asr(raw, args.asr), apply_asr(adv, args.asr)
        if not adv:
            raise SystemExit("A data/adv hívásokhoz nincs ASR. Futtasd: py scripts\\make_audio.py \"data\\adv\\*.jsonl\" "
                             "majd py scripts\\run_asr.py")
    orig_ids = {d["orig"] for d in adv}
    A = [d for d in raw if d["id"] in orig_ids]
    adv = [d for d in adv if d["orig"] in {a["id"] for a in A}]
    T = [d for d in raw if d["id"] not in orig_ids]
    print(f"Tanítás: {len(T)} hívás | teszt: {len(A)} eredeti + {len(adv)} átfogalmazott csalás | szöveg: {args.text}")

    results = {}
    # 1) char baseline
    m = train(T, "char", True)
    sc = {**score_dialogs(m, A, True), **score_dialogs(m, adv, True)}
    results["char n-gram (egylépcsős)"] = (summarize(A, sc), summarize(adv, sc))
    # 2) TF-IDF taktika
    det = TacticDetector(seed=args.seed).fit(T)
    sc = {d["id"]: det.score(d)[0] for d in A + adv}
    results["taktika, TF-IDF"] = (summarize(A, sc), summarize(adv, sc))
    # 3) huBERT taktika
    oof = ROOT / "results" / f"hubert_turn_probs_{args.text}.jsonl"
    hold = ROOT / "results" / f"hubert_adv_probs_{args.text}.jsonl"
    if oof.exists() and hold.exists():
        pre = load_stage1(str(oof))
        pre.update(load_stage1(str(hold)))       # A és A' a holdout-modell (A nélkül tanított) jóslatával
        missing = [d["id"] for d in T + A + adv if d["id"] not in pre]
        if missing:
            print(f"FIGYELEM: {len(missing)} hívásra nincs huBERT-jóslat (pl. {missing[0]}); a huBERT-sor kimarad.")
        else:
            det = TacticDetector(seed=args.seed, pre=pre).fit(T)
            sc = {d["id"]: det.score(d)[0] for d in A + adv}
            results["taktika, huBERT"] = (summarize(A, sc), summarize(adv, sc))
    else:
        print(f"(huBERT-sor kihagyva: hiányzik {oof.name if not oof.exists() else hold.name})")

    print("\n=== Kijátszási teszt: felismerési arány az EREDETI → ÁTFOGALMAZOTT csalásokon ===")
    print(f"{'modell':<26} | " + " | ".join(f"τ={t}".center(17) for t in TAUS) + " | átl. max pontszám")
    for name, (o, a) in results.items():
        cells = [f"{o[f'felismeres_{t}']:>5.0%} → {a[f'felismeres_{t}']:>4.0%} ({100*(a[f'felismeres_{t}']-o[f'felismeres_{t}']):+.0f})"
                 for t in TAUS]
        print(f"{name:<26} | " + " | ".join(cells) + f" | {o['max_score_atlag']:.2f} → {a['max_score_atlag']:.2f}")

    out = ROOT / "results" / f"adversarial_{args.text}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({k: {"eredeti": v[0], "atfogalmazott": v[1]} for k, v in results.items()},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nEredmény mentve: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
