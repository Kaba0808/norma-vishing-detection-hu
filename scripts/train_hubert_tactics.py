"""1. lépcső neurális változata: huBERT finomhangolása turn-szintű taktikafelismerésre (többcímkés).

Ugyanazt a dialógus-szerinti 5-szörös felosztást használja (seed=42), mint a train_tactic.py, és minden hívó-
megszólalásra out-of-fold valószínűségeket ment. Ezeket a train_tactic.py --stage1 kapcsolóval lehet
a TF-IDF helyett használni, így a két 1. lépcső közvetlenül összevethető.

CPU-n fut (Ryzen 5 4650U: kb. 5–10 perc/fold). Kimenet:
    results/hubert_turn_probs_<text>.jsonl   – {"id", "i", "probs": {TAG: p}}
    results/hubert_tactics_<text>.json       – turn-szintű F1 taktikánként

Használat:
    py scripts/train_hubert_tactics.py --text asr
    py scripts/train_hubert_tactics.py --text asr --epochs 4 --folds 5
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402

TAGS = ["AUTH", "THREAT", "URGENCY", "ISOLATION", "TRUST", "PROBE", "OBJECTION", "REQUEST", "SAFE_ADVICE"]


def turn_samples(dialogs):
    """(szöveg, előző felhasználói megszólalás, címkevektor, (id, i)) minden hívó-megszólalásra."""
    out = []
    for d in dialogs:
        for i, t in enumerate(d["turns"]):
            if t["speaker"] != "remote":
                continue
            prev = d["turns"][i - 1]["text"] if i > 0 and d["turns"][i - 1]["speaker"] == "user" else ""
            out.append((t["text"], prev, [1.0 if tag in t["tags"] else 0.0 for tag in TAGS], (d["id"], i)))
    return out


def folds(dialogs, k, seed):
    y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)  # azonos a train_tactic.py-val
    return list(skf.split(np.zeros(len(y)), y))


def train_fold(train_s, test_s, args, fold_no):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.manual_seed(args.seed + fold_no)
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model, num_labels=len(TAGS), problem_type="multi_label_classification")
    model.train()

    def enc(batch):
        return tok([b[0] for b in batch], [b[1] for b in batch], truncation=True, max_length=args.max_len,
                   padding=True, return_tensors="pt")

    Y = np.array([s[2] for s in train_s])
    pos = Y.sum(0)
    pos_weight = torch.tensor(np.clip((len(Y) - pos) / np.maximum(pos, 1), 1.0, 10.0), dtype=torch.float32)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps_per_epoch = math.ceil(len(train_s) / args.batch)
    total = steps_per_epoch * args.epochs
    warm = max(1, int(0.1 * total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * max(0.0, (total - s) / max(1, total - warm)))

    step, t0 = 0, time.time()
    rng = random.Random(args.seed + fold_no)
    for ep in range(args.epochs):
        order = list(range(len(train_s)))
        rng.shuffle(order)
        run = 0.0
        for b in range(0, len(order), args.batch):
            batch = [train_s[j] for j in order[b:b + args.batch]]
            x = enc(batch)
            y = torch.tensor([s[2] for s in batch], dtype=torch.float32)
            logits = model(**x).logits
            loss = loss_fn(logits, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            run += loss.item()
        el = time.time() - t0
        print(f"   fold {fold_no} | epoch {ep + 1}/{args.epochs} | loss {run / steps_per_epoch:.3f} | "
              f"{el / 60:.1f} perc, hátra kb. {el / step * (total - step) / 60:.1f} perc", flush=True)

    model.eval()
    probs = []
    with torch.no_grad():
        for b in range(0, len(test_s), 32):
            batch = test_s[b:b + 32]
            probs.append(torch.sigmoid(model(**enc(batch)).logits).numpy())
    return np.vstack(probs) if probs else np.zeros((0, len(TAGS)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--model", default="SZTAKI-HLT/hubert-base-cc")
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--max-len", type=int, default=128)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--holdout", default=None,
                    help="kijátszási teszt: pl. data/adv/adv01.jsonl – egy modell a többi hívásból, jóslat az eredetire és az átfogalmazottra")
    args = ap.parse_args()

    import torch
    torch.set_num_threads(args.threads)

    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)

    if args.holdout:                                   # ---- kijátszási teszt mód
        adv = load_dialogs(args.holdout)
        if args.text == "asr":
            adv = apply_asr(adv, args.asr)
        orig = {d["orig"] for d in adv}
        train_d = [d for d in dialogs if d["id"] not in orig]
        test_d = [d for d in dialogs if d["id"] in orig] + adv
        train_s, test_s = turn_samples(train_d), turn_samples(test_d)
        print(f"Kijátszási teszt: tanítás {len(train_d)} hívás ({len(train_s)} megszólalás), "
              f"jóslat {len(test_d)} hívásra ({len(test_s)} megszólalás)")
        P = train_fold(train_s, test_s, args, 1)
        out_path = ROOT / "results" / f"hubert_adv_probs_{args.text}.jsonl"
        out_path.parent.mkdir(exist_ok=True)
        with out_path.open("w", encoding="utf-8") as fo:
            for s_, p in zip(test_s, P):
                fo.write(json.dumps({"id": s_[3][0], "i": s_[3][1],
                                     "probs": {t: round(float(v), 4) for t, v in zip(TAGS, p)}}) + "\n")
        print(f"Kész: {out_path}\nKövetkező: py scripts\\eval_adversarial.py --text {args.text}")
        return

    split = folds(dialogs, args.folds, args.seed)
    print(f"{len(dialogs)} párbeszéd, {len(turn_samples(dialogs))} hívó-megszólalás, modell: {args.model}")

    out_path = ROOT / "results" / f"hubert_turn_probs_{args.text}.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    all_true, all_pred = [], []
    t_start = time.time()
    with out_path.open("w", encoding="utf-8") as fo:
        for k, (tr, te) in enumerate(split, 1):
            train_s = turn_samples([dialogs[i] for i in tr])
            test_s = turn_samples([dialogs[i] for i in te])
            print(f"\n== Fold {k}/{len(split)}: {len(train_s)} tanító, {len(test_s)} teszt megszólalás", flush=True)
            P = train_fold(train_s, test_s, args, k)
            for s, p in zip(test_s, P):
                fo.write(json.dumps({"id": s[3][0], "i": s[3][1],
                                     "probs": {t: round(float(v), 4) for t, v in zip(TAGS, p)}}) + "\n")
                all_true.append(s[2])
                all_pred.append(p >= 0.5)
            fo.flush()

    T, Pp = np.array(all_true, dtype=bool), np.array(all_pred, dtype=bool)
    report = {}
    print(f"\n=== huBERT taktikafelismerés (turn-szint, out-of-fold, szöveg: {args.text}) – "
          f"{(time.time() - t_start) / 60:.1f} perc ===")
    for j, tag in enumerate(TAGS):
        tp = int((T[:, j] & Pp[:, j]).sum())
        prec, rec = tp / max(1, Pp[:, j].sum()), tp / max(1, T[:, j].sum())
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        report[tag] = {"f1": round(f1, 3), "precision": round(prec, 3), "recall": round(rec, 3), "n": int(T[:, j].sum())}
        print(f"  {tag:<12} F1 {f1:.2f}  (pontosság {prec:.2f}, felidézés {rec:.2f}, n={int(T[:, j].sum())})")
    (ROOT / "results" / f"hubert_tactics_{args.text}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nValószínűségek: {out_path}")
    print(f"Következő lépés: py scripts\\train_tactic.py --text {args.text} --stage1 \"{out_path}\"")


if __name__ == "__main__":
    main()
