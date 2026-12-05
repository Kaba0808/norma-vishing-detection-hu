"""A végső modell befagyasztása (24-es doksi 2.3): a models/final/ minden fájljának SHA-256 kivonata + a kód és a
tanítóadat kivonata egy FREEZE.json-ba. A holdout CSAK ezután nyitható meg, és a score_holdout.py ezt ellenőrzi.

    py scripts/freeze_model.py            # egyszer, a Kaggle 2 kimenetének letöltése és kicsomagolása után
    py scripts/freeze_model.py --verify   # bármikor

Elvárt szerkezet (a Kaggle 2 final_models.zip-je ide csomagolandó ki):
    models/final/hubert/tags_s42/ … tags_s44/, req_s42/ … req_s44/   (model.pt, meta.json, config.json, tokenizer)
    models/final/policy/policy.pkl, meta.json
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "models" / "final"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    files = {p.relative_to(FINAL).as_posix(): sha(p) for p in sorted(FINAL.rglob("*"))
             if p.is_file() and p.name != "FREEZE.json"}
    code = {f"scripts/{p.name}": sha(p) for p in sorted((ROOT / "scripts").glob("*.py"))}
    spec = {f"data_spec/{p.name}": sha(p) for p in sorted((ROOT / "data_spec").glob("*")) if p.is_file()}
    data = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted((ROOT / "data" / "v2" / "raw").glob("*.jsonl"))}
    data.update({p.relative_to(ROOT).as_posix(): sha(p) for p in sorted((ROOT / "data" / "asr").glob("*.jsonl"))})
    return files, code, spec, data


def agg(d: dict) -> str:
    return hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(d.items())).encode()).hexdigest()


def check_structure(files):
    errs = []
    for task in ("tags", "req"):
        dirs = sorted({k.split("/")[1] for k in files if k.startswith(f"hubert/{task}_s") and k.endswith("model.pt")})
        if not dirs:
            errs.append(f"nincs huBERT {task} modell (models/final/hubert/{task}_s*/model.pt)")
        for dname in dirs:
            meta_p = FINAL / "hubert" / dname / "meta.json"
            if not meta_p.exists():
                errs.append(f"hiányzik: hubert/{dname}/meta.json")
                continue
            m = json.loads(meta_p.read_text(encoding="utf-8"))
            if m.get("model_pt_sha256") != files.get(f"hubert/{dname}/model.pt"):
                errs.append(f"hubert/{dname}: a model.pt kivonata nem egyezik a meta.json-nal (sérült letöltés?)")
    pm = FINAL / "policy" / "meta.json"
    if not pm.exists() or "policy/policy.pkl" not in files:
        errs.append("nincs models/final/policy/policy.pkl + meta.json")
    elif json.loads(pm.read_text(encoding="utf-8")).get("policy_pkl_sha256") != files["policy/policy.pkl"]:
        errs.append("policy.pkl kivonata nem egyezik a meta.json-nal")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    fz = FINAL / "FREEZE.json"
    files, code, spec, data = collect()
    if a.verify:
        if not fz.exists():
            sys.exit("Nincs befagyasztott modell (models/final/FREEZE.json).")
        old = json.loads(fz.read_text(encoding="utf-8"))
        bad = [k for k in set(old["model_files"]) | set(files) if old["model_files"].get(k) != files.get(k)]
        print("MODELL RENDBEN" if not bad else f"ELTÉRÉS a befagyasztott modelltől: {sorted(bad)[:5]}",
              "| modell-kivonat:", agg(files))
        for name, cur, key in (("kód", code, "code"), ("spec", spec, "spec"), ("DEV-adat", data, "data")):
            if agg(cur) != old[f"{key}_aggregate"]:
                print(f"  figyelem: a {name} változott a befagyasztás óta (a modellt nem érinti, de dokumentálandó)")
        sys.exit(1 if bad else 0)
    if fz.exists():
        sys.exit(f"Már befagyasztva: {fz}. Ellenőrzés: --verify. Újrafagyasztás csak indokolt, naplózott döntéssel (fájl törlése kézzel).")
    errs = check_structure(files)
    if errs:
        print("NEM fagyasztható:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    out = {"frozen_at": datetime.datetime.now().isoformat(timespec="seconds"), "model_files": files,
           "model_aggregate": agg(files), "code_aggregate": agg(code), "spec_aggregate": agg(spec),
           "data_aggregate": agg(data), "policy_meta": json.loads((FINAL / "policy" / "meta.json").read_text(encoding="utf-8"))}
    fz.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"BEFAGYASZTVA: {len(files)} modellfájl | MODELL-KIVONAT: {out['model_aggregate']}")
    print(f"τ(5%) = {out['policy_meta']['tau']['fp05']:.4f} | DEV-CV AUC {out['policy_meta']['dev_cv']['auc']:.3f}")


if __name__ == "__main__":
    main()
