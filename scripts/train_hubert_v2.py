"""1. lépcső, v2: huBERT többfeladatos finomhangolása – taktikák + kéréstípus egyetlen modellben.

Minden hívó-megszólalásra két kimenet (közös huBERT-enkóder, két fej):
  * taktikák (9, többcímkés):      AUTH, THREAT, URGENCY, ISOLATION, TRUST, PROBE, OBJECTION, REQUEST, SAFE_ADVICE
  * kéréstípus (17, egycímkés):    csak a REQUEST megszólalásokon tanul (káros ÉS ártalmatlan típusok)
Bemenet: [az aktuális megszólalás] || [az előző felhasználói megszólalás].
--task both | tags | req:  a két fej együtt, vagy KÜLÖN modellként (ajánlott: tags + req külön, lásd lent).
  * tags: csak taktikák (mint v1)              → results/hubert_v2_tags_turn_probs_<text>.jsonl
  * req:  csak kéréstípus, a REQUEST megszólalásokon tanul, minden hívói megszólalásra jósol
                                                → results/hubert_v2_req_turn_probs_<text>.jsonl
  Mérés (240 hívás, 2026-11-21): a közös (both) tanításnál a taktikafej alultanul (taktika-veszteség 0,6 vs v1 0,3;
  2,25 jósolt taktika / megszólalás az 1,0 helyett), a kéréstípus-fej viszont hasznos → külön modellek.
A hívó szerepét a train_policy.py a bemutatkozásból becsli (külön modell).

Javítás (2026-11-21): az első változat a hívó bemutatkozását minden megszólalás elé fűzte. Emiatt a taktikafej
a bemutatkozás szavait minden mondatban látta (átlag 2,5 jósolt taktika / megszólalás az 1,0 helyett,
AUTH-pontosság a későbbi megszólalásokon 0,22). Most a bemenet csak az aktuális megszólalás, mint v1-ben.

Ugyanaz az 5-szörös, dialógus szerinti felosztás (seed=42), mint a többi szkriptben → out-of-fold kimenet:
    results/hubert_v2_turn_probs_<text>.jsonl  – {"id","i","probs":{TAG:p},"req":{TYPE:p}}
Ezt a train_policy.py --stage1 kapcsolója olvassa.

Használat (a v2 címkékhez előbb: py scripts\\build_v2.py):
    py scripts\\train_hubert_v2.py --text asr --smoke        # 1-2 perces próba, hogy minden működik-e
    py scripts\\train_hubert_v2.py --text asr                # teljes futás (CPU-n kb. 1,5 óra)
    py scripts\\train_hubert_v2.py --text asr --holdout data\\v2\\adv\\adv01.jsonl   # kijátszási teszt
GPU (pl. Kaggle T4/P100) automatikusan használatba kerül, ha elérhető; a kód ugyanaz.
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
import yaml
from sklearn.model_selection import StratifiedKFold

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402

TAGS = ["AUTH", "THREAT", "URGENCY", "ISOLATION", "TRUST", "PROBE", "OBJECTION", "REQUEST", "SAFE_ADVICE"]
POL = yaml.safe_load((ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8"))
ROLES, RTYPES = POL["roles"], POL["request_types"]


def turn_samples(dialogs):
    """(első szegmens, második szegmens, taktika-vektor, kéréstípus-index vagy -1, szerep-index, (id, i))."""
    out = []
    for d in dialogs:
        role = ROLES.index(d["caller_role"]) if d.get("caller_role") in ROLES else -1
        for i, t in enumerate(d["turns"]):
            if t["speaker"] != "remote":
                continue
            prev = d["turns"][i - 1]["text"] if i > 0 and d["turns"][i - 1]["speaker"] == "user" else ""
            first = t["text"]                     # NINCS bemutatkozás-előtag (lásd a fejléc javítási megjegyzését)
            rt = RTYPES.index(t["request_type"]) if t.get("request_type") in RTYPES else -1
            out.append((first, prev, [1.0 if g in t["tags"] else 0.0 for g in TAGS], rt, role, (d["id"], i)))
    return out


def nested_subset(dialogs, n, seed=0):
    """Egymásba ágyazott részhalmaz: a 200-as része a 300-asnak stb. (fix véletlen sorrend osztályonként)."""
    rng = random.Random(seed)
    out = []
    for lab in ("scam", "legit"):
        ds = sorted((d for d in dialogs if d["label"] == lab), key=lambda d: d["id"])
        rng.shuffle(ds)
        out += ds[: n // 2]
    return sorted(out, key=lambda d: d["id"])


def folds(dialogs, k, seed, group=False):
    from groups import cv_split
    return cv_split(dialogs, k, seed, group)    # group=True: az ikerpárok egy foldban (StratifiedGroupKFold)


def build_model(name):
    import torch
    from transformers import AutoModel

    class MultiHead(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.enc = AutoModel.from_pretrained(name)
            h = self.enc.config.hidden_size
            self.drop = torch.nn.Dropout(0.1)
            self.tags = torch.nn.Linear(h, len(TAGS))
            self.req = torch.nn.Linear(h, len(RTYPES))

        def forward(self, **x):
            out = self.enc(**x)
            z = out.pooler_output if getattr(out, "pooler_output", None) is not None else out.last_hidden_state[:, 0]
            z = self.drop(z)                      # előtanított pooler, mint a v1 BertForSequenceClassification-ben
            return self.tags(z), self.req(z)

    return MultiHead()


def train_fold(train_s, test_s, args, fold_no, return_model=False):
    import torch
    from transformers import AutoTokenizer

    torch.manual_seed(args.seed + fold_no)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")   # Kaggle/Colab GPU-n automatikusan GPU
    tok = AutoTokenizer.from_pretrained(args.model)
    model = build_model(args.model).to(dev)
    model.train()

    def enc(batch):
        x = tok([b[0] for b in batch], [b[1] for b in batch], truncation="longest_first", max_length=args.max_len,
                padding=True, return_tensors="pt")
        return {k: v.to(dev) for k, v in x.items()}

    Y = np.array([s[2] for s in train_s])
    pos = Y.sum(0)
    pos_w = torch.tensor(np.clip((len(Y) - pos) / np.maximum(pos, 1), 1.0, 10.0), dtype=torch.float32).to(dev)
    bce = torch.nn.BCEWithLogitsLoss(pos_weight=pos_w)
    # kéréstípus: inverz gyakoriságú osztálysúly (a ritka PIN/kripto/hitel típus se vesszen el); --req-unweighted = régi
    rq = np.array([s[3] for s in train_s if s[3] >= 0])
    cnt = np.bincount(rq, minlength=len(RTYPES)).astype(float) if len(rq) else np.ones(len(RTYPES))
    w_req = np.clip(len(rq) / (len(RTYPES) * np.maximum(cnt, 1)), 0.5, 5.0)
    ce_req = torch.nn.CrossEntropyLoss(ignore_index=-1, weight=None if args.req_unweighted else
                                       torch.tensor(w_req, dtype=torch.float32).to(dev))
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    spe = math.ceil(len(train_s) / args.batch)
    total = spe * args.epochs if not args.max_steps else min(args.max_steps, spe * args.epochs)
    warm = max(1, int(0.1 * total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * max(0.0, (total - s) / max(1, total - warm)))

    step, t0 = 0, time.time()
    rng = random.Random(args.seed + fold_no)
    for ep in range(args.epochs):
        order = list(range(len(train_s)))
        rng.shuffle(order)
        run = run_t = run_q = 0.0
        nb = 0
        for b in range(0, len(order), args.batch):
            if step >= total:
                break
            batch = [train_s[j] for j in order[b:b + args.batch]]
            lt, lq = model(**enc(batch))
            y_t = torch.tensor([s[2] for s in batch], dtype=torch.float32).to(dev)
            y_q = torch.tensor([s[3] for s in batch], dtype=torch.long).to(dev)
            l_t = bce(lt, y_t) if args.task != "req" else torch.zeros((), device=dev)
            l_q = ce_req(lq, y_q) if (args.task != "tags" and (y_q >= 0).any()) else torch.zeros((), device=dev)
            loss = l_t + (0.5 if args.task == "both" else 1.0) * l_q
            run_t += l_t.item()
            run_q += l_q.item()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            nb += 1
            run += loss.item()
        el = time.time() - t0
        print(f"   fold {fold_no} | epoch {ep + 1}/{args.epochs} | loss {run / max(1, nb):.3f} "
              f"(taktika {run_t / max(1, nb):.3f}, kéréstípus {run_q / max(1, nb):.3f}) | "
              f"{el / 60:.1f} perc, hátra kb. {el / max(1, step) * (total - step) / 60:.1f} perc", flush=True)
        if step >= total:
            break

    model.eval()
    if return_model:                              # --final: a teljes DEV-en tanított modell kell, nem jóslat
        return model, tok
    PT, PQ = [], []
    with torch.no_grad():
        for b in range(0, len(test_s), 32):
            lt, lq = model(**enc(test_s[b:b + 32]))
            PT.append(torch.sigmoid(lt).cpu().numpy())
            PQ.append(torch.softmax(lq, -1).cpu().numpy())
    return np.vstack(PT), np.vstack(PQ)


TASK = "both"


def write_rows(fo, test_s, PT, PQ):
    for s, pt, pq in zip(test_s, PT, PQ):
        row = {"id": s[5][0], "i": s[5][1]}
        if TASK != "req":
            row["probs"] = {t: round(float(v), 4) for t, v in zip(TAGS, pt)}
        if TASK != "tags":
            row["req"] = {t: round(float(v), 4) for t, v in zip(RTYPES, pq)}
        fo.write(json.dumps(row) + "\n")


def train_subset(samples):
    """A req feladat csak a kérés-megszólalásokon tanul (a többin nincs kéréstípus)."""
    return [s for s in samples if s[3] >= 0] if TASK == "req" else samples


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--model", default="SZTAKI-HLT/hubert-base-cc")
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--max-len", type=int, default=160)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-steps", type=int, default=0, help="legfeljebb ennyi lépés foldonként (0 = korlátlan)")
    ap.add_argument("--smoke", action="store_true", help="gyors próba: 1 fold, 30 lépés, kis teszthalmaz")
    ap.add_argument("--holdout", default=None, help="kijátszási teszt, pl. data\\v2\\adv\\adv01.jsonl")
    ap.add_argument("--task", choices=["both", "tags", "req"], default="both")
    ap.add_argument("--group", action="store_true", help="ikerpárok ugyanabba a foldba (szivárgásmentes CV)")
    ap.add_argument("--req-unweighted", action="store_true", help="abláció: kéréstípus-veszteség osztálysúly nélkül")
    ap.add_argument("--final", default=None,
                    help="VÉGSŐ modell: tanítás a teljes korpuszon (CV nélkül), mentés ide: <DIR>/<task>_s<seed>/ (fp16 súlyok)")
    ap.add_argument("--extra-test", default=None,
                    help="REF-O pillanatkép (pl. data/frozen/REF600_ORIGINAL): a fold-modell ezt a változatot is pontozza → *_refO.jsonl")
    ap.add_argument("--subset", type=int, default=0,
                    help="tanulási görbéhez: csak N hívás (fele csalás, fele valódi; egymásba ágyazott, fix sorrend)")
    args = ap.parse_args()
    global TASK
    TASK = args.task
    suffix = (("" if args.task == "both" else f"_{args.task}") + (f"_n{args.subset}" if args.subset else "")
              + (f"_s{args.seed}" if args.seed != 42 else ""))      # 3 seed (24-es doksi): a 42-es a régi név

    import torch
    torch.set_num_threads(args.threads)
    print("Eszköz:", f"GPU ({torch.cuda.get_device_name(0)})" if torch.cuda.is_available() else f"CPU ({args.threads} szál)")

    dialogs = load_dialogs(args.data)
    if not dialogs or "caller_role" not in dialogs[0]:
        sys.exit("Hiányoznak a v2 címkék. Futtasd előbb: py scripts\\build_v2.py")
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    if args.subset:
        dialogs = nested_subset(dialogs, args.subset)
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    refo = None
    if args.extra_test:
        from refo import load_refo
        refo = load_refo(args.extra_test, args.text)

    if args.final:
        if args.task == "both" or args.subset or args.smoke:
            sys.exit("--final csak --task tags vagy req mellett, részhalmaz és próbafutás nélkül")
        import hashlib
        dst = Path(args.final) / f"{args.task}_s{args.seed}"
        dst.mkdir(parents=True, exist_ok=True)
        train_s = train_subset(turn_samples(dialogs))
        print(f"VÉGSŐ modell [{args.task}, seed {args.seed}]: {len(dialogs)} hívás, {len(train_s)} megszólalás")
        model, tok = train_fold(train_s, [], args, 0, return_model=True)
        sd = {k: v.half() if v.is_floating_point() else v for k, v in model.state_dict().items()}
        torch.save(sd, dst / "model.pt")
        tok.save_pretrained(dst)
        model.enc.config.save_pretrained(dst)
        data_hash = hashlib.sha256("".join(sorted(f"{d['id']}:{json.dumps(d['turns'], ensure_ascii=False)}"
                                                  for d in dialogs)).encode()).hexdigest()
        meta = {"task": args.task, "seed": args.seed, "base_model": args.model, "epochs": args.epochs, "lr": args.lr,
                "max_len": args.max_len, "batch": args.batch, "text": args.text, "n_dialogs": len(dialogs),
                "TAGS": TAGS, "RTYPES": RTYPES, "train_data_sha256": data_hash,
                "model_pt_sha256": hashlib.sha256((dst / "model.pt").read_bytes()).hexdigest()}
        (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Mentve: {dst}  | model.pt SHA-256: {meta['model_pt_sha256']}")
        return

    if args.holdout:
        adv = load_dialogs(args.holdout)
        if args.text == "asr":
            adv = apply_asr(adv, args.asr)
        orig = {d["orig"] for d in adv}
        train_d = [d for d in dialogs if d["id"] not in orig]
        test_d = [d for d in dialogs if d["id"] in orig] + adv
        train_s, test_s = train_subset(turn_samples(train_d)), turn_samples(test_d)
        print(f"Kijátszási teszt: tanítás {len(train_d)} hívás, jóslat {len(test_d)} hívásra")
        PT, PQ = train_fold(train_s, test_s, args, 1)
        out_path = out_dir / f"hubert_v2{suffix}_adv_probs_{args.text}.jsonl"
        with out_path.open("w", encoding="utf-8") as fo:
            write_rows(fo, test_s, PT, PQ)
        print(f"Kész: {out_path}")
        return

    split = folds(dialogs, args.folds, args.seed, args.group)
    if args.smoke:
        split = split[:1]
        args.max_steps = 30
    print(f"{len(dialogs)} párbeszéd, {len(turn_samples(dialogs))} hívó-megszólalás, modell: {args.model}"
          + ("  [PRÓBAFUTÁS]" if args.smoke else ""))
    out_path = out_dir / (f"hubert_v2{suffix}_turn_probs_{args.text}.jsonl" if not args.smoke else "hubert_v2_smoke.jsonl")
    tT, tP, rq_ok, rq_grp = [], [], [], []
    fo_ref = None
    if refo is not None and not args.smoke:
        from refo import refo_path
        fo_ref = open(refo_path(str(out_path)), "w", encoding="utf-8")
    n_ref = 0
    from stats import norm_groups
    from train_policy import M_POL, RTYPES as PRT
    grp = norm_groups(M_POL, PRT)
    t_start = time.time()
    with out_path.open("w", encoding="utf-8") as fo:
        for k, (tr, te) in enumerate(split, 1):
            train_s = train_subset(turn_samples([dialogs[i] for i in tr]))
            test_s = turn_samples([dialogs[i] for i in te])
            if args.smoke:
                test_s = test_s[:64]
            print(f"\n== Fold {k}/{len(split)}: {len(train_s)} tanító, {len(test_s)} teszt megszólalás", flush=True)
            ref_s = turn_samples([refo[dialogs[i]["id"]] for i in te if dialogs[i]["id"] in refo]) if fo_ref else []
            PT, PQ = train_fold(train_s, test_s + ref_s, args, k)
            if ref_s:                                   # ugyanaz a fold-modell pontozza a REF-O változatot is
                write_rows(fo_ref, ref_s, PT[len(test_s):], PQ[len(test_s):])
                fo_ref.flush()
                n_ref += len({s[5][0] for s in ref_s})
                PT, PQ = PT[:len(test_s)], PQ[:len(test_s)]
            write_rows(fo, test_s, PT, PQ)
            fo.flush()
            for s, pt, pq in zip(test_s, PT, PQ):
                tT.append(s[2])
                tP.append(pt >= 0.5)
                if s[3] >= 0:
                    rq_ok.append(int(pq.argmax()) == s[3])
                    rq_grp.append(grp.get(RTYPES[int(pq.argmax())]) == grp.get(RTYPES[s[3]]))

    if fo_ref:
        fo_ref.close()
        print(f"REF-O pontozva: {n_ref} hívás → {refo_path(str(out_path))}")
    T, Pp = np.array(tT, dtype=bool), np.array(tP, dtype=bool)
    rep = {}
    print(f"\n=== huBERT v2 [{args.task}] (out-of-fold, szöveg: {args.text}) – {(time.time() - t_start) / 60:.1f} perc ===")
    for j, tag in enumerate(TAGS if args.task != "req" else []):
        tp = int((T[:, j] & Pp[:, j]).sum())
        prec, rec = tp / max(1, Pp[:, j].sum()), tp / max(1, T[:, j].sum())
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        rep[tag] = {"f1": round(f1, 3), "precision": round(prec, 3), "recall": round(rec, 3), "n": int(T[:, j].sum())}
        print(f"  {tag:<12} F1 {f1:.2f}  (pontosság {prec:.2f}, felidézés {rec:.2f}, n={int(T[:, j].sum())})")
    if args.task != "tags":     # a tags-feladat nem tanítja a kéréstípus-fejet → ott a szám értelmetlen, nem írjuk ki
        rep["request_type_acc"] = round(float(np.mean(rq_ok)), 3) if rq_ok else None
        rep["request_group_acc"] = round(float(np.mean(rq_grp)), 3) if rq_grp else None
        print(f"  kéréstípus-pontosság (kérés-megszólalásokon): {rep['request_type_acc']}"
              f"  | norma-ekvivalens csoport: {rep['request_group_acc']}")
    if args.task != "req":
        print(f"  átlagos jósolt taktikaszám / megszólalás: {Pp.sum(1).mean():.2f}  (arany: {T.sum(1).mean():.2f})")
    if args.smoke:
        print("\nA próbafutás rendben lefutott. Indulhat a teljes: py scripts\\train_hubert_v2.py --text asr")
        return
    (out_dir / f"hubert_v2{suffix}_report_{args.text}.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"\nValószínűségek: {out_path}")


if __name__ == "__main__":
    main()
