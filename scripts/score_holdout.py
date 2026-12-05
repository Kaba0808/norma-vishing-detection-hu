"""EGYSZERI holdout-vizsga a BEFAGYASZTOTT modellel (24-es doksi 2.2–2.3). Laptopon, CPU-n fut; a holdout nem hagyja el a gépet.

    set HUVISH_FINAL_HOLDOUT=1            (PowerShell: $env:HUVISH_FINAL_HOLDOUT = "1")
    py scripts/score_holdout.py HX
    py scripts/score_holdout.py ADV
    py scripts/score_holdout.py REAL

Előfeltételek (bármelyik hibája → leáll, pontozás nincs):
  1. models/final/FREEZE.json létezik, és minden modellfájl kivonata egyezik (freeze_model.py --verify logika);
  2. a holdout/<rész>/SEAL.sha256 pecsét egyezik (seal_holdout.py --verify logika);
  3. ehhez a részhez még NINCS eredmény (results/holdout/holdout_<rész>.json) – egyszeri vizsga;
  4. minden hívásnak van gépi átirata (holdout/<rész>/asr/*.jsonl).
A küszöbök (τ 5% / 10%) a DEV-ből rögzítettek (models/final/policy/meta.json) – itt SEMMI nem hangolódik.
Kimenet: results/holdout/holdout_<rész>.json + .md (csak összesített számok és hívásazonosítók, szöveg nélkül).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402
import freeze_model  # noqa: E402
from stats import bootstrap_ci, wilson  # noqa: E402
from train_tactic import TAGS as TAGS_T  # noqa: E402
from train_policy import RTYPES as RTYPES_P  # noqa: E402

FINAL = ROOT / "models" / "final"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_seal(base: Path) -> tuple[bool, str]:
    files = sorted(p for p in base.rglob("*") if p.is_file() and p.name not in ("SEAL.sha256", "ACCESS_LOG.txt"))
    lines = [f"{sha(p)}  {p.relative_to(base).as_posix()}" for p in files]
    total = hashlib.sha256("\n".join(lines).encode()).hexdigest()
    seal = base / "SEAL.sha256"
    old = seal.read_text(encoding="utf-8").splitlines() if seal.exists() else []
    return (bool(old) and old[:-1] == lines), total


def samples(d):
    out = []
    for i, t in enumerate(d["turns"]):
        if t["speaker"] != "remote":
            continue
        prev = d["turns"][i - 1]["text"] if i > 0 and d["turns"][i - 1]["speaker"] == "user" else ""
        out.append((t["text"], prev, (d["id"], i)))       # i = a megszólalás sorszáma, mint a train_hubert_v2-ben
    return out


def hubert_predict(model_dir: Path, S):
    import torch
    from transformers import AutoConfig, AutoModel, AutoTokenizer
    meta = json.loads((model_dir / "meta.json").read_text(encoding="utf-8"))

    class MultiHead(torch.nn.Module):          # azonos a train_hubert_v2.build_model-lel, de letöltés nélkül
        def __init__(self):
            super().__init__()
            self.enc = AutoModel.from_config(AutoConfig.from_pretrained(model_dir))
            h = self.enc.config.hidden_size
            self.drop = torch.nn.Dropout(0.1)
            self.tags = torch.nn.Linear(h, len(meta["TAGS"]))
            self.req = torch.nn.Linear(h, len(meta["RTYPES"]))

        def forward(self, **x):
            out = self.enc(**x)
            z = out.pooler_output if getattr(out, "pooler_output", None) is not None else out.last_hidden_state[:, 0]
            return self.tags(self.drop(z)), self.req(self.drop(z))

    tok = AutoTokenizer.from_pretrained(model_dir)
    m = MultiHead()
    sd = torch.load(model_dir / "model.pt", map_location="cpu")
    m.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in sd.items()})
    m.eval()
    PT, PQ = [], []
    with torch.no_grad():
        for b in range(0, len(S), 32):
            x = tok([s[0] for s in S[b:b + 32]], [s[1] for s in S[b:b + 32]], truncation="longest_first",
                    max_length=meta["max_len"], padding=True, return_tensors="pt")
            lt, lq = m(**x)
            PT.append(torch.sigmoid(lt).numpy())
            PQ.append(torch.softmax(lq, -1).numpy())
    return meta, np.vstack(PT), np.vstack(PQ)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["HX", "ADV", "REAL"])
    ap.add_argument("--text", choices=["asr", "clean"], default="asr")
    a = ap.parse_args()
    out_dir = ROOT / "results" / "holdout"
    out_json = out_dir / f"holdout_{a.part}.json"
    if out_json.exists():
        sys.exit(f"Ehhez a részhez már van eredmény ({out_json}). A holdout-vizsga EGYSZERI – nem futtatom újra.")
    if os.environ.get("HUVISH_FINAL_HOLDOUT") != "1":
        sys.exit("A holdout zárolva: HUVISH_FINAL_HOLDOUT=1 kell (csak a befagyasztott modell végső vizsgájához).")
    fz = FINAL / "FREEZE.json"
    if not fz.exists():
        sys.exit("Nincs befagyasztott modell (py scripts/freeze_model.py).")
    frozen = json.loads(fz.read_text(encoding="utf-8"))
    files, *_ = freeze_model.collect()
    bad = [k for k in set(frozen["model_files"]) | set(files) if frozen["model_files"].get(k) != files.get(k)]
    if bad:
        sys.exit(f"A modell eltér a befagyasztottól: {sorted(bad)[:5]}")
    base = ROOT / "holdout" / a.part
    ok, total = verify_seal(base)
    if not ok:
        sys.exit(f"A holdout/{a.part} pecsétje NEM egyezik (vagy nincs pecsét) – a vizsga nem indul. Összesítő: {total}")
    print(f"Modell: {frozen['model_aggregate'][:16]}… (befagyasztva {frozen['frozen_at']}) | pecsét {a.part}: {total[:16]}… RENDBEN")

    D = load_dialogs(str(base / "raw" / "*.jsonl"))          # naplózott hozzáférés (holdout/ACCESS_LOG.txt)
    n0 = len(D)
    if a.text == "asr":
        D = apply_asr(D, str(base / "asr" / "*.jsonl"))
        if len(D) != n0:
            sys.exit(f"{n0 - len(D)} holdout-hívásnak nincs átirata – előbb make_audio + run_asr a holdout/{a.part}-ra.")
    S = [s for d in D for s in samples(d)]
    pol_meta = frozen["policy_meta"]
    P = {"tags": [], "req": []}
    seeds_used = {}
    for task in ("tags", "req"):
        for md in sorted((FINAL / "hubert").glob(f"{task}_s*")):
            meta, pt, pq = hubert_predict(md, S)
            if task == "tags":
                P[task].append(np.array([[r[meta["TAGS"].index(t)] for t in TAGS_T] for r in pt]))
            else:
                P[task].append(np.array([[r[meta["RTYPES"].index(t)] for t in RTYPES_P] for r in pq]))
            seeds_used.setdefault(task, []).append(md.name)
            print(f"  {md.name}: {len(S)} megszólalás pontozva")
    pre = collections.defaultdict(dict)
    pre_q = collections.defaultdict(dict)
    PT, PQ = np.mean(P["tags"], axis=0), np.mean(P["req"], axis=0)
    for s, t, q in zip(S, PT, PQ):
        pre[s[2][0]][s[2][1]] = t
        pre_q[s[2][0]][s[2][1]] = q
    det = pickle.loads((FINAL / "policy" / "policy.pkl").read_bytes())
    if det.pre is not None:
        det.pre = dict(pre)
    if det.pre_q is not None:
        det.pre_q = dict(pre_q)
    scores = {d["id"]: det.score(d)[0] for d in D}

    tau5, tau10 = pol_meta["tau"]["fp05"], pol_meta["tau"]["fp10"]
    sc = [d for d in D if d["label"] == "scam"]
    lg = [d for d in D if d["label"] == "legit"]
    res = {"part": a.part, "n": len(D), "n_scam": len(sc), "n_legit": len(lg), "seal": total,
           "model_aggregate": frozen["model_aggregate"], "scored_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "seeds": seeds_used, "tau": {"fp05": tau5, "fp10": tau10}, "dev_cv": pol_meta["dev_cv"]}
    if sc and lg:
        ci = bootstrap_ci(D, scores)
        res["auc"] = list(ci["AUC"])
        res["note_auc"] = "hívásonkénti (osztályon belül rétegzett) bootstrap: a holdout független szerzőtől, ikerpárok nélkül"
    for name, tau in (("fp05", tau5), ("fp10", tau10)):
        if sc:
            k = sum(scores[d["id"]].max() > tau for d in sc)
            res[f"felismeres_{name}"] = [*wilson(k, len(sc)), int(k), len(sc)]
        if lg:
            k = sum(scores[d["id"]].max() > tau for d in lg)
            res[f"teves_riasztas_{name}"] = [*wilson(k, len(lg)), int(k), len(lg)]
    per = collections.defaultdict(lambda: [0, 0])
    for d in D:
        per[d["scenario"]][0] += int(scores[d["id"]].max() > tau5)
        per[d["scenario"]][1] += 1
    res["per_scenario_fp05"] = {k: {"riasztas": v[0], "n": v[1]} for k, v in sorted(per.items())}
    res["call_scores_max"] = {d["id"]: round(float(scores[d["id"]].max()), 4) for d in D}
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    f = lambda r: f"{r[0]:.1%} [{r[1]:.1%}–{r[2]:.1%}] ({r[3]}/{r[4]})"
    md = [f"# Holdout-vizsga: {a.part} – {res['scored_at']}", "",
          f"Befagyasztott modell: `{frozen['model_aggregate']}` · pecsét: `{total}`", "",
          f"n = {len(D)} ({len(sc)} csalás / {len(lg)} valódi) · τ a DEV-ből: 5% → {tau5:.4f}, 10% → {tau10:.4f}", ""]
    if "auc" in res:
        md.append(f"- **AUC:** {res['auc'][0]:.3f} [{res['auc'][1]:.3f}–{res['auc'][2]:.3f}]")
    for name, lab in (("fp05", "≤5%"), ("fp10", "≤10%")):
        if f"felismeres_{name}" in res:
            md.append(f"- **Felismerés a DEV {lab}-os küszöbén:** {f(res[f'felismeres_{name}'])}")
        if f"teves_riasztas_{name}" in res:
            md.append(f"- **Téves riasztás ugyanott:** {f(res[f'teves_riasztas_{name}'])}")
    md += ["", "| forgatókönyv | riasztás τ(5%) | n |", "|---|---|---|"]
    md += [f"| {k} | {v['riasztas']} | {v['n']} |" for k, v in res["per_scenario_fp05"].items()]
    (out_dir / f"holdout_{a.part}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[4:10]))
    print(f"→ {out_json}")


if __name__ == "__main__":
    main()
