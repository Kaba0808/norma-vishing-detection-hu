"""T8 – egyetértés a korpusz címkéi és egy második annotátor között (Cohen-κ, tételszintű bootstrap CI).

    py scripts/t8_kappa.py results/t8/llm_answers.csv --name llm
    py scripts/t8_kappa.py results/t8/items_kitoltve.csv --name sajat     (az items.csv kitöltve, Excelből mentve)

Bemenet: soronként `tétel;címkék;kéréstípus` (a 3 promptválasz egymás alá másolva), vagy a kitöltött items.csv.
Elfogadás (20-as doksi): κ ≥ 0,6 a fő címkéknél; a gyengébbeket közöljük. Kimenet: results/t8/kappa_<name>.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT  # noqa: E402
from train_tactic import TAGS  # noqa: E402


def kappa(a, b):
    a, b = list(a), list(b)
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def parse(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip().strip("`")
        m = re.match(r"^\**(T\d{3})\**\s*;", line)
        if not m:
            continue
        parts = [p.strip() for p in line.split(";")]
        tags, rt = (parts[-2], parts[-1]) if len(parts) >= 3 else ("-", "NINCS")
        tg = sorted({t.strip().upper() for t in tags.split(",") if t.strip() and t.strip() != "-"})
        out[m.group(1)] = {"tags": tg, "rt": (rt or "NINCS").strip().upper()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answers")
    ap.add_argument("--name", default="llm")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--vs", default=None,
                    help="a korpusz-címkék helyett egy MÁSIK annotátor válaszfájljához mér (pl. két LLM egymással) – "
                         "ez mutatja meg, mennyire egyértelműek maguk a címkedefiníciók")
    a = ap.parse_args()
    key = json.loads((ROOT / "results" / "t8" / "key.json").read_text(encoding="utf-8"))
    if a.vs:
        key = parse(a.vs)
    ans = parse(a.answers)
    miss = sorted(set(key) - set(ans))
    unk = sorted({t for v in ans.values() for t in v["tags"]} - set(TAGS))
    print(f"válasz: {len(ans)} / {len(key)} tétel" + (f" – HIÁNYZIK {len(miss)}: {miss[:8]}" if miss else ""))
    if unk:
        print(f"ismeretlen címkék a válaszban (figyelmen kívül): {unk}")
    ids = [k for k in key if k in ans]
    if len(ids) < 100:
        sys.exit("Kevesebb mint 100 értékelhető tétel – egészítsd ki a hiányzókat.")
    rng = np.random.default_rng(0)
    res = {"name": a.name, "n": len(ids), "tags": {}, "request": {}}

    def boot(fa, fb):
        k0 = kappa(fa, fb)
        vals = []
        fa, fb = np.array(fa, dtype=object), np.array(fb, dtype=object)
        for _ in range(a.n_boot):
            s = rng.integers(0, len(fa), len(fa))
            if len(set(fa[s])) > 1 or len(set(fb[s])) > 1:
                vals.append(kappa(fa[s], fb[s]))
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return round(k0, 3), round(float(lo), 3), round(float(hi), 3)

    ref_name = Path(a.vs).stem if a.vs else "korpusz-címkék"
    print(f"\n=== T8: {ref_name} kontra „{a.name}” (n = {len(ids)}, tételszintű bootstrap) ===")
    print(f"{'címke':<12} {'korpusz':>7} {'annot.':>7}   κ [95% CI]")
    for t in TAGS:
        ga = [t in key[i]["tags"] for i in ids]
        gb = [t in ans[i]["tags"] for i in ids]
        k = boot(ga, gb)
        res["tags"][t] = {"kappa": k, "n_corpus": sum(ga), "n_annot": sum(gb)}
        flag = "" if k[0] >= 0.6 else "  ← < 0,6"
        print(f"{t:<12} {sum(ga):>7} {sum(gb):>7}   {k[0]:.2f} [{k[1]:.2f}–{k[2]:.2f}]{flag}")
    rt_a = [key[i]["rt"] for i in ids]
    rt_b = [ans[i]["rt"] for i in ids]
    k = boot(rt_a, rt_b)
    res["request"]["type_kappa_incl_NINCS"] = k
    both = [i for i in ids if key[i]["rt"] != "NINCS" and ans[i]["rt"] != "NINCS"]
    acc = np.mean([key[i]["rt"] == ans[i]["rt"] for i in both]) if both else float("nan")
    res["request"]["type_agreement_when_both_request"] = [round(float(acc), 3), len(both)]
    print(f"\nkéréstípus (NINCS-csel együtt, {len(set(rt_a) | set(rt_b))} kategória): κ {k[0]:.2f} [{k[1]:.2f}–{k[2]:.2f}]")
    print(f"kéréstípus-egyezés, ha mindkettő kérést jelölt: {acc:.1%} (n = {len(both)})")
    main_tags = ["AUTH", "THREAT", "URGENCY", "REQUEST"]
    ok = all(res["tags"][t]["kappa"][0] >= 0.6 for t in main_tags)
    print(f"\nfő címkék ({', '.join(main_tags)}) κ ≥ 0,6: {'IGEN' if ok else 'NEM'}")
    dst = ROOT / "results" / "t8" / f"kappa_{a.name}.json"
    dst.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"→ {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
