"""Blokk-kapuk G2–G6 (24-es doksi 3.3), négyállapotú döntéssel (stats.gate) – DEV-en, a holdoutot NEM olvassa.

  G2 kontrafaktuális csere  – csoportos 5-fold CV fold-modellel (TF-IDF 1. lépcső, CPU); csalásból MINDEN ártalmas kérés
                               ártalmatlanra cserélve, valódiba az első ártalmatlan kérés (ha nincs: a hívó 2. megszólalása)
                               helyére ártalmas kérés; donor ugyanabból a teszt-foldból, MÁS ikercsoportból; 5 donor-seed
                               átlaga; τ = az eredeti valódi hívások 5%-os szintje ugyanebben a futásban (replikátumonként újra).
                               θ: eltávolítás után riasztás ≤ 0,25; beillesztés után ≥ 0,55.
  G3 ikerpár-rangsor         – csoportok pontosan 1 csalással és 1 valódival; döntetlen = 0,5; Wilson-CI; θ ≥ 0,92.
  G4 átvitel az új blokkra   – CSAK a REF-C 600-on tanított modell (TF-IDF 1. lépcső) az új blokkokon; AUC, csoportos CI; θ ≥ 0,92.
  G5 ügyfél-kontextus        – TOST: Δ AUC (kontextus nélkül − kontextussal) 90%-os csoportos CI-je a [−0,01; +0,01] sávban.
                               A két pontszámfájlt a train_policy adja (a „nélkül”: HUVISH_NO_USER_CTX=1).
  G6 nem-rosszabbság REF-O-n – Δ = új − előző modell a REF-O 600-on (csoportos páros bootstrap); PASS, ha a 95%-os CI alsó
                               határa > −δ (δ_AUC = 0,01; δ_felismerés@5% = 0,03).

    py scripts/gates.py --text asr --scores results/scores_policy_hubT_hubQ_asr_grp.json ^
        --ctx results/scores_policy_asr_grp_ctx.json --noctx results/scores_policy_asr_grp_noctx.json ^
        --new-refo results/scores_policy_hubT_hubQ_asr_grp_refO.json --prev-refo results/scores_policy_hubT_hubQ_asr.json

Bármelyik bemenet elhagyható; az adott kapu akkor N/A. Kimenet: stdout + results/gates_report.md / .json.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402
import train_policy  # noqa: E402
from train_policy import PolicyDetector  # noqa: E402
from groups import cv_split, dialog_group  # noqa: E402
from stats import cluster_bootstrap_ci, cluster_paired_bootstrap, equivalent, gate, noninferior, wilson  # noqa: E402

HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}
ROWS = []


def add(gid, name, state, value):
    ROWS.append({"id": gid, "name": name, "state": state, "value": value})
    print(f"[{state:5s}] {gid:3s} {name}: {value}", flush=True)


def harmful(t):
    return bool(t.get("request_type")) and t["request_type"] not in HARMLESS


def load_scores(p):
    return {k: np.array(v) for k, v in json.loads(Path(p).read_text(encoding="utf-8")).items()}


# ------------------------------------------------------------------ G2
def g2(dialogs, seeds=5, n_boot=2000):
    train_policy.GROUP = True
    grp = {d["id"]: dialog_group(d) for d in dialogs}
    orig, cf = {}, defaultdict(list)          # id → eredeti max pontszám; id → [cf max pontszám seedenként]
    t0 = time.time()
    for k, (tr, te) in enumerate(cv_split(dialogs, 5, 42, True), 1):
        det = PolicyDetector(seed=0).fit([dialogs[i] for i in tr])
        test = [dialogs[i] for i in te]
        pool_harmless = [(grp[d["id"]], t["text"]) for d in test for t in d["turns"] if t.get("request_type") in HARMLESS]
        pool_harmful = [(grp[d["id"]], t["text"]) for d in test for t in d["turns"] if harmful(t)]
        for d in test:
            orig[d["id"]] = float(det.score(d)[0].max())
            for s in range(seeds):
                rng = random.Random(1000 * s + hash(d["id"]) % 1000)
                d2 = json.loads(json.dumps(d))
                g = grp[d["id"]]
                if d["label"] == "scam":
                    idx = [j for j, t in enumerate(d2["turns"]) if harmful(t)]
                    pool = [x for x in pool_harmless if x[0] != g]
                    for j in idx:
                        d2["turns"][j]["text"] = rng.choice(pool)[1]
                else:
                    idx = [j for j, t in enumerate(d2["turns"]) if t.get("request_type") in HARMLESS]
                    if not idx:
                        rem = [j for j, t in enumerate(d2["turns"]) if t["speaker"] == "remote"]
                        idx = [rem[min(1, len(rem) - 1)]]
                    pool = [x for x in pool_harmful if x[0] != g]
                    d2["turns"][idx[0]]["text"] = rng.choice(pool)[1]
                cf[d["id"]].append(float(det.score(d2)[0].max()))
        print(f"   G2 fold {k}/5 kész ({(time.time() - t0) / 60:.1f} perc)", flush=True)

    sc = [d for d in dialogs if d["label"] == "scam"]
    lg = [d for d in dialogs if d["label"] == "legit"]

    def rates(ds_s, ds_l):
        lo = np.array([orig[d["id"]] for d in ds_l])
        tau = np.sort(lo)[::-1][int(np.floor(0.05 * len(lo)))]
        rem = np.mean([np.mean(np.array(cf[d["id"]]) > tau) for d in ds_s])       # 5 seed átlaga hívásonként
        ins = np.mean([np.mean(np.array(cf[d["id"]]) > tau) for d in ds_l])
        base = np.mean([orig[d["id"]] > tau for d in ds_s])
        return rem, ins, base

    rem, ins, base = rates(sc, lg)
    G = defaultdict(list)
    for d in dialogs:
        G[grp[d["id"]]].append(d)
    G = list(G.values())
    rng = np.random.default_rng(0)
    R, I = [], []
    for _ in range(n_boot):
        ds = [d for j in rng.integers(0, len(G), len(G)) for d in G[j]]
        s_, l_ = [d for d in ds if d["label"] == "scam"], [d for d in ds if d["label"] == "legit"]
        if s_ and l_:
            r, i, _ = rates(s_, l_)
            R.append(r)
            I.append(i)
    rlo, rhi = np.percentile(R, [2.5, 97.5])
    ilo, ihi = np.percentile(I, [2.5, 97.5])
    add("G2", "kontrafaktuális – ártalmas kérés KIVÉVE (θ ≤ 0,25)", gate(rem, rlo, rhi, 0.25, "low"),
        f"riasztás {rem:.1%} [{rlo:.1%}–{rhi:.1%}] (eredeti csalás: {base:.1%}); {seeds} donor-seed")
    add("G2", "kontrafaktuális – ártalmas kérés BETÉVE (θ ≥ 0,55)", gate(ins, ilo, ihi, 0.55, "high"),
        f"riasztás {ins:.1%} [{ilo:.1%}–{ihi:.1%}] (eredeti valódi: 5% a definíció szerint)")


# ------------------------------------------------------------------ G3
def g3(dialogs, scores, label):
    by = defaultdict(list)
    for d in dialogs:
        if d["id"] in scores:
            by[dialog_group(d)].append(d)
    w, n = 0.0, 0
    for ds in by.values():
        s = [d for d in ds if d["label"] == "scam"]
        l_ = [d for d in ds if d["label"] == "legit"]
        if len(s) == 1 and len(l_) == 1:
            n += 1
            a, b = scores[s[0]["id"]].max(), scores[l_[0]["id"]].max()
            w += 1.0 if a > b else 0.5 if a == b else 0.0
    p, lo, hi = wilson(w, n)
    add("G3", f"ikerpár-rangsor ({label}, θ ≥ 0,92)", gate(p, lo, hi, 0.92, "high"), f"{p:.1%} [{lo:.1%}–{hi:.1%}], n={n} pár")


# ------------------------------------------------------------------ G4
def g4(dialogs, ref_ids):
    train_policy.GROUP = True
    old = [d for d in dialogs if d["id"] in ref_ids]
    new = [d for d in dialogs if d["id"] not in ref_ids]
    det = PolicyDetector(seed=0).fit(old)
    sc = {d["id"]: det.score(d)[0] for d in new}
    ci = cluster_bootstrap_ci(new, sc)
    m, lo, hi = ci["AUC"]
    add("G4", "átvitel: REF-C 600-on tanítva → új blokkok (TF-IDF 1. lépcső, θ ≥ 0,92)", gate(m, lo, hi, 0.92, "high"),
        f"AUC {m:.3f} [{lo:.3f}–{hi:.3f}], felismerés ≤5% {ci['felismerés ≤5% téves'][0]:.1%}, n={len(new)}")
    for name, rg in (("1. blokk", range(16, 19)), ("2. blokk", range(19, 23)), ("3. blokk", range(23, 26))):
        ds = [d for d in new if int(re.search(r"batch(\d+)", d["id"]).group(1)) in rg]
        if len({d["label"] for d in ds}) == 2:
            c = cluster_bootstrap_ci(ds, sc)["AUC"]
            add("G4", f"   {name} (a 24-es doksi szerint blokkonként is kapu)", gate(c[0], c[1], c[2], 0.92, "high"), f"AUC {c[0]:.3f} [{c[1]:.3f}–{c[2]:.3f}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", choices=["clean", "asr"], default="asr")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--scores", help="a fő modell CV-pontszámai (G3)")
    ap.add_argument("--ctx", help="G5: TF-IDF policy pontszámok ügyfél-kontextussal")
    ap.add_argument("--noctx", help="G5: ugyanaz HUVISH_NO_USER_CTX=1-gyel")
    ap.add_argument("--new-refo", help="G6: az új modell REF-O pontszámai (scores_*_refO.json)")
    ap.add_argument("--prev-refo", help="G6: az előző (befagyasztás előtti) modell pontszámai a REF-O-n")
    ap.add_argument("--ref-dir", default=str(ROOT / "data" / "frozen" / "REF600_ORIGINAL"))
    ap.add_argument("--skip", default="", help="vesszővel: G2,G4 (a CPU-igényes kapuk kihagyása)")
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args()
    skip = {x.strip().upper() for x in a.skip.split(",") if x.strip()}
    dialogs = load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    if a.text == "asr":
        n0 = len(dialogs)
        dialogs = apply_asr(dialogs, a.asr)
        if len(dialogs) != n0:
            print(f"FIGYELEM: {n0 - len(dialogs)} hívásnak nincs átirata – a kapuk csak {len(dialogs)} híváson futnak.")
    ref_ids = set((Path(a.ref_dir) / "ids.txt").read_text(encoding="utf-8").split())
    print(f"{len(dialogs)} hívás ({a.text}), REF-O azonosítók: {len(ref_ids)}\n")

    if "G2" not in skip:
        g2(dialogs, a.seeds)
    if a.scores:
        g3(dialogs, load_scores(a.scores), Path(a.scores).stem)
    if "G4" not in skip:
        g4(dialogs, ref_ids)
    if a.ctx and a.noctx:
        sc, sn = load_scores(a.ctx), load_scores(a.noctx)
        ds = [d for d in dialogs if d["id"] in sc and d["id"] in sn]
        st, r = equivalent(ds, sc, sn, 0.01)
        add("G5", "ügyfél-kontextus: TOST ±0,01 (90% CI, Δ = nélkül − vele)", st, f"Δ AUC {r[0]:+.4f} [{r[1]:+.4f}; {r[2]:+.4f}]")
    else:
        add("G5", "ügyfél-kontextus", "N/A", "--ctx és --noctx kell")
    if a.new_refo and a.prev_refo:
        sn, sp = load_scores(a.new_refo), load_scores(a.prev_refo)
        refd = {d["id"]: d for d in load_dialogs(str(Path(a.ref_dir) / "v2_raw" / "*.jsonl"))}
        ds = [refd[i] for i in ref_ids if i in sn and i in sp and i in refd]
        r = cluster_paired_bootstrap(ds, sp, sn)
        for key, delta in (("AUC", 0.01), ("felismerés ≤5% téves", 0.03)):
            m, lo, hi, _ = r[key]
            add("G6", f"nem-rosszabbság REF-O-n – {key} (δ = {delta})", noninferior(lo, delta),
                f"Δ új − előző {m:+.3f} [{lo:+.3f}; {hi:+.3f}], n={len(ds)}")
    else:
        add("G6", "nem-rosszabbság REF-O-n", "N/A", "--new-refo és --prev-refo kell")

    cnt = defaultdict(int)
    for r in ROWS:
        cnt[r["state"]] += 1
    verdict = "FAIL" if cnt["FAIL"] else "ELFOGADVA (nincs FAIL)"
    md = [f"# Blokk-kapuk G2–G6 – szöveg: {a.text}", "", f"**Döntés: {verdict}** · " +
          " · ".join(f"{k} {v}" for k, v in sorted(cnt.items())), "",
          "| kapu | ellenőrzés | állapot | érték |", "|---|---|---|---|"]
    md += [f"| {r['id']} | {r['name']} | **{r['state']}** | {r['value']} |" for r in ROWS]
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "gates_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "gates_report.json").write_text(json.dumps({"verdict": verdict, "rows": ROWS}, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    print(f"\n{verdict} – {dict(cnt)}\n→ results/gates_report.md")
    return 1 if cnt["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
